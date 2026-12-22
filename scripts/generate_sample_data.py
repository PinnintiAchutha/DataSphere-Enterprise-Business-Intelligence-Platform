"""Generate local sample CSV/Excel/JSON datasets in data/samples/."""

from pathlib import Path

from datasphere.datasets.sample_generator import SampleDatasetGenerator


def main() -> None:
    """Write realistic sample datasets locally for immediate BI exploration."""
    out_dir = Path("data/samples")
    out_dir.mkdir(parents=True, exist_ok=True)
    SampleDatasetGenerator.generate_sales_dataset(500).to_csv(out_dir / "enterprise_sales.csv", index=False)
    SampleDatasetGenerator.generate_customers_dataset(250).to_csv(out_dir / "enterprise_customers.csv", index=False)
    SampleDatasetGenerator.generate_inventory_dataset(120).to_csv(out_dir / "enterprise_inventory.csv", index=False)
    SampleDatasetGenerator.generate_employees_dataset(150).to_csv(out_dir / "enterprise_employees.csv", index=False)
    SampleDatasetGenerator.generate_marketing_dataset(80).to_csv(out_dir / "enterprise_marketing.csv", index=False)
    print(f"Sample datasets generated in {out_dir.resolve()}")


if __name__ == "__main__":
    main()
