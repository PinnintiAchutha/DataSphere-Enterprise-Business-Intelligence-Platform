"""Multi-format dataset parser and exporter supporting CSV, Excel, JSON, XML, and SQLite."""

import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from datasphere.core.constants import DatasetFormat
from datasphere.core.exceptions import DataProcessingError


class DatasetParser:
    """Reads structured tabular datasets from local files into Pandas DataFrames."""

    @staticmethod
    def detect_format(file_path: Path) -> DatasetFormat:
        """Infer DatasetFormat from file extension."""
        suffix = file_path.suffix.lower().lstrip(".")
        mapping = {
            "csv": DatasetFormat.CSV,
            "tsv": DatasetFormat.CSV,
            "xlsx": DatasetFormat.EXCEL,
            "xls": DatasetFormat.EXCEL,
            "json": DatasetFormat.JSON,
            "xml": DatasetFormat.XML,
            "db": DatasetFormat.SQLITE,
            "sqlite": DatasetFormat.SQLITE,
            "sqlite3": DatasetFormat.SQLITE,
        }
        fmt = mapping.get(suffix)
        if fmt is None:
            raise DataProcessingError(f"Unsupported dataset file extension '.{suffix}'.")
        return fmt

    @classmethod
    def load_dataframe(
        cls,
        file_path: Path,
        *,
        fmt: DatasetFormat | None = None,
        sheet_name: str | int = 0,
        table_name: str | None = None,
    ) -> pd.DataFrame:
        """Load a local dataset file into a Pandas DataFrame."""
        if not file_path.exists():
            raise DataProcessingError(f"Dataset file not found: {file_path}")

        effective_fmt = fmt or cls.detect_format(file_path)
        try:
            if effective_fmt == DatasetFormat.CSV:
                sep = "\t" if file_path.suffix.lower() == ".tsv" else ","
                return pd.read_csv(file_path, sep=sep)
            if effective_fmt == DatasetFormat.EXCEL:
                return pd.read_excel(file_path, sheet_name=sheet_name)
            if effective_fmt == DatasetFormat.JSON:
                return pd.read_json(file_path)
            if effective_fmt == DatasetFormat.XML:
                return cls._load_xml(file_path)
            if effective_fmt == DatasetFormat.SQLITE:
                return cls._load_sqlite(file_path, table_name=table_name)
        except DataProcessingError:
            raise
        except Exception as exc:
            raise DataProcessingError(
                f"Failed to parse {effective_fmt.value} dataset '{file_path.name}': {exc}"
            ) from exc

        raise DataProcessingError(f"Unhandled format: {effective_fmt}")

    @staticmethod
    def _load_xml(file_path: Path) -> pd.DataFrame:
        tree = ET.parse(file_path)
        root = tree.getroot()
        rows: list[dict[str, str | None]] = []
        for child in root:
            row = {elem.tag: elem.text for elem in child}
            if row:
                rows.append(row)
        return pd.DataFrame(rows)

    @staticmethod
    def _load_sqlite(file_path: Path, table_name: str | None = None) -> pd.DataFrame:
        with sqlite3.connect(file_path) as conn:
            if not table_name:
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
                )
                row = cursor.fetchone()
                if row is None:
                    raise DataProcessingError("SQLite file contains no user tables.")
                table_name = str(row[0])
            return pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn)


class DatasetExporter:
    """Exports Pandas DataFrames to CSV, Excel, JSON, or XML files."""

    @staticmethod
    def export_dataframe(
        df: pd.DataFrame,
        output_path: Path,
        fmt: DatasetFormat,
    ) -> Path:
        """Write DataFrame to `output_path` in the requested format."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if fmt == DatasetFormat.CSV:
                df.to_csv(output_path, index=False)
            elif fmt == DatasetFormat.EXCEL:
                df.to_excel(output_path, index=False, engine="openpyxl")
            elif fmt == DatasetFormat.JSON:
                df.to_json(output_path, orient="records", indent=2, date_format="iso")
            elif fmt == DatasetFormat.XML:
                root = ET.Element("records")
                for record in df.to_dict(orient="records"):
                    rec_el = ET.SubElement(root, "record")
                    for key, val in record.items():
                        col_el = ET.SubElement(rec_el, str(key).replace(" ", "_"))
                        col_el.text = "" if pd.isna(val) else str(val)
                tree = ET.ElementTree(root)
                tree.write(output_path, encoding="utf-8", xml_declaration=True)
            else:
                raise DataProcessingError(f"Unsupported export format: {fmt.value}")
        except DataProcessingError:
            raise
        except Exception as exc:
            raise DataProcessingError(f"Failed to export dataset: {exc}") from exc
        return output_path
