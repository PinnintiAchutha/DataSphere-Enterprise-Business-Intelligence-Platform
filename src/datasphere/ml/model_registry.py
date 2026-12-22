"""Local ML Model Registry for training, saving, loading, and scoring Scikit-learn models."""

from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.metrics import accuracy_score, r2_score
from sklearn.model_selection import train_test_split

from datasphere.core.config import Settings, get_settings
from datasphere.core.exceptions import NotFoundError, ValidationError


class LocalModelRegistry:
    """Persists trained Scikit-learn models and evaluation metadata locally using joblib."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._models_dir = self._settings.data_dir / "models"
        self._models_dir.mkdir(parents=True, exist_ok=True)

    def train_and_register_classifier(
        self,
        *,
        tenant_id: str,
        model_name: str,
        df: pd.DataFrame,
        feature_cols: list[str],
        target_col: str,
    ) -> dict[str, Any]:
        """Train a RandomForestClassifier, evaluate accuracy, and save artifact locally."""
        clean = df[feature_cols + [target_col]].dropna()
        if len(clean) < 20:
            raise ValidationError("Need at least 20 complete rows to train classifier.")
        x = clean[feature_cols].to_numpy(dtype=float)
        y = clean[target_col].to_numpy(dtype=int)
        x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, random_state=42)
        clf = RandomForestClassifier(n_estimators=60, random_state=42)
        clf.fit(x_tr, y_tr)
        acc = float(accuracy_score(y_te, clf.predict(x_te)))

        return self._save_artifact(
            tenant_id=tenant_id,
            model_name=model_name,
            task_type="classification",
            model=clf,
            feature_cols=feature_cols,
            metrics={"accuracy": round(acc, 4)},
        )

    def train_and_register_regressor(
        self,
        *,
        tenant_id: str,
        model_name: str,
        df: pd.DataFrame,
        feature_cols: list[str],
        target_col: str,
    ) -> dict[str, Any]:
        """Train a GradientBoostingRegressor, evaluate R2, and save artifact locally."""
        clean = df[feature_cols + [target_col]].dropna()
        if len(clean) < 20:
            raise ValidationError("Need at least 20 complete rows to train regressor.")
        x = clean[feature_cols].to_numpy(dtype=float)
        y = clean[target_col].to_numpy(dtype=float)
        x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, random_state=42)
        reg = GradientBoostingRegressor(n_estimators=60, random_state=42)
        reg.fit(x_tr, y_tr)
        r2 = float(r2_score(y_te, reg.predict(x_te)))

        return self._save_artifact(
            tenant_id=tenant_id,
            model_name=model_name,
            task_type="regression",
            model=reg,
            feature_cols=feature_cols,
            metrics={"r2_score": round(r2, 4)},
        )

    def _save_artifact(
        self,
        *,
        tenant_id: str,
        model_name: str,
        task_type: str,
        model: Any,
        feature_cols: list[str],
        metrics: dict[str, float],
    ) -> dict[str, Any]:
        tenant_dir = self._models_dir / tenant_id
        tenant_dir.mkdir(parents=True, exist_ok=True)
        model_path = tenant_dir / f"{model_name}.joblib"
        meta_path = tenant_dir / f"{model_name}.meta.json"
        joblib.dump(model, model_path)
        metadata = {
            "model_name": model_name,
            "task_type": task_type,
            "feature_cols": feature_cols,
            "metrics": metrics,
            "saved_at": datetime.now(UTC).isoformat(),
            "artifact_path": str(model_path),
        }
        meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return metadata

    def predict(
        self, tenant_id: str, model_name: str, records: list[dict[str, float]]
    ) -> list[Any]:
        """Load a registered local model and score new records."""
        model_path = self._models_dir / tenant_id / f"{model_name}.joblib"
        meta_path = self._models_dir / tenant_id / f"{model_name}.meta.json"
        if not model_path.exists() or not meta_path.exists():
            raise NotFoundError(f"Model '{model_name}' is not registered.")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        model = joblib.load(model_path)
        df = pd.DataFrame(records)[meta["feature_cols"]]
        preds = model.predict(df.to_numpy(dtype=float))
        return [p.item() if hasattr(p, "item") else p for p in preds]

    def list_models(self, tenant_id: str) -> list[dict[str, Any]]:
        """List all registered models for a tenant."""
        tenant_dir = self._models_dir / tenant_id
        if not tenant_dir.exists():
            return []
        return [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(tenant_dir.glob("*.meta.json"))
        ]
