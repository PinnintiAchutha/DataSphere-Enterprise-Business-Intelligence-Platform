"""Tests for LocalModelRegistry."""

from datasphere.core.config import Settings
from datasphere.datasets.sample_generator import SampleDatasetGenerator
from datasphere.ml.model_registry import LocalModelRegistry


def test_local_model_registry_classifier_and_regressor(test_settings: Settings) -> None:
    """LocalModelRegistry should train, persist, list, and score classifiers and regressors."""
    reg = LocalModelRegistry(test_settings)

    cust_df = SampleDatasetGenerator.generate_customers_dataset(rows=100)
    clf_meta = reg.train_and_register_classifier(
        tenant_id="t-1",
        model_name="churn_rf",
        df=cust_df,
        feature_cols=["tenure_months", "monthly_spend", "support_tickets", "nps_score"],
        target_col="churned",
    )
    assert clf_meta["metrics"]["accuracy"] >= 0.5
    preds = reg.predict(
        "t-1",
        "churn_rf",
        [{"tenure_months": 3, "monthly_spend": 250.0, "support_tickets": 9, "nps_score": 2}],
    )
    assert preds[0] in (0, 1)

    sales_df = SampleDatasetGenerator.generate_sales_dataset(rows=100)
    reg_meta = reg.train_and_register_regressor(
        tenant_id="t-1",
        model_name="rev_gbr",
        df=sales_df,
        feature_cols=["quantity", "unit_price", "discount"],
        target_col="revenue",
    )
    assert reg_meta["metrics"]["r2_score"] > 0.7
    assert len(reg.list_models("t-1")) == 2
