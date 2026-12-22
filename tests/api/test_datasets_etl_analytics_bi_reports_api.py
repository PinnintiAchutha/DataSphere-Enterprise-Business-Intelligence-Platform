"""End-to-end API tests for Datasets, ETL, Analytics, ML, BI, and Reporting."""

from fastapi.testclient import TestClient

from datasphere.datasets.sample_generator import SampleDatasetGenerator


def _login_admin(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@datasphere.io", "password": "Admin@12345"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_datasets_etl_and_quality_e2e(api_client: TestClient) -> None:
    """Uploading a CSV, assessing quality, cleaning, and running ETL should work end-to-end."""
    hdrs = _login_admin(api_client)
    ws_list = api_client.get("/api/v1/tenants/workspaces", headers=hdrs).json()
    ws_id = ws_list[0]["id"]

    df = SampleDatasetGenerator.generate_sales_dataset(rows=15, seed=7)
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    upload = api_client.post(
        "/api/v1/datasets/upload",
        data={"workspace_id": ws_id, "name": "E2E Sales"},
        files={"file": ("e2e_sales.csv", csv_bytes, "text/csv")},
        headers=hdrs,
    )
    assert upload.status_code == 201, upload.text
    ds_id = upload.json()["id"]

    preview = api_client.get(f"/api/v1/datasets/{ds_id}/preview?limit=5", headers=hdrs)
    assert preview.status_code == 200
    assert len(preview.json()["rows"]) == 5

    quality = api_client.get(f"/api/v1/datasets/{ds_id}/quality", headers=hdrs)
    assert quality.status_code == 200
    assert quality.json()["overall_score"] == 100.0

    clean = api_client.post(f"/api/v1/datasets/{ds_id}/clean", headers=hdrs)
    assert clean.status_code == 200
    assert clean.json()["version_number"] == 2

    pipe = api_client.post(
        "/api/v1/etl/pipelines",
        json={
            "workspace_id": ws_id,
            "name": "E2E Sales Load",
            "target_table": "dw_fact_sales",
            "source_dataset_id": ds_id,
        },
        headers=hdrs,
    )
    assert pipe.status_code == 201
    run = api_client.post(
        f"/api/v1/etl/pipelines/{pipe.json()['id']}/run", headers=hdrs
    )
    assert run.status_code == 200
    assert run.json()["rows_loaded"] == 15


def test_analytics_ml_bi_and_reporting_e2e(api_client: TestClient) -> None:
    """Warehouse summary, domain analytics, ML forecasting/churn, BI query, and PDF report should succeed."""
    hdrs = _login_admin(api_client)
    ws_id = api_client.get("/api/v1/tenants/workspaces", headers=hdrs).json()[0]["id"]

    assert api_client.get("/api/v1/etl/warehouse/summary", headers=hdrs).status_code == 200
    assert api_client.get("/api/v1/analytics/kpis", headers=hdrs).status_code == 200
    assert api_client.get("/api/v1/analytics/pnl", headers=hdrs).status_code == 200
    assert api_client.get("/api/v1/analytics/sales", headers=hdrs).status_code == 200
    for dom in ("customers", "inventory", "employees", "marketing"):
        assert api_client.get(f"/api/v1/analytics/domains/{dom}", headers=hdrs).status_code == 200

    assert api_client.get("/api/v1/analytics/statistics/warehouse", headers=hdrs).status_code == 200
    assert api_client.get("/api/v1/analytics/anomalies/revenue", headers=hdrs).status_code == 200

    fc = api_client.get("/api/v1/ml/forecast/revenue?horizon=4", headers=hdrs)
    assert fc.status_code == 200
    assert len(fc.json()["forecast"]) == 4

    assert api_client.get("/api/v1/ml/churn", headers=hdrs).status_code == 200
    assert api_client.get("/api/v1/ml/segmentation", headers=hdrs).status_code == 200

    bi_q = api_client.post(
        "/api/v1/bi/query",
        json={
            "spec": {
                "source": "warehouse:dw_fact_sales",
                "group_by": ["region"],
                "aggregations": {"revenue": "sum"},
            }
        },
        headers=hdrs,
    )
    assert bi_q.status_code == 200
    assert bi_q.json()["row_count"] == 4

    rep = api_client.post(
        "/api/v1/reports/generate",
        json={"workspace_id": ws_id, "name": "Q4 Board Deck", "export_format": "pdf"},
        headers=hdrs,
    )
    assert rep.status_code == 201
    dl = api_client.get(f"/api/v1/reports/{rep.json()['id']}/download", headers=hdrs)
    assert dl.status_code == 200
    assert len(dl.content) > 100
