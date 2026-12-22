"""API RBAC enforcement and HTTP error status code tests."""

from fastapi.testclient import TestClient


def test_api_unauthenticated_and_rbac_forbidden(api_client: TestClient) -> None:
    """API should return 401 without credentials and 403 when viewer attempts admin/write ops."""
    assert api_client.get("/api/v1/users").status_code == 401

    reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "viewer1@datasphere.io",
            "username": "viewer1",
            "full_name": "Viewer One",
            "password": "ViewerPass123",
        },
    )
    assert reg.status_code == 201

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "viewer1@datasphere.io", "password": "ViewerPass123"},
    )
    hdrs = {"Authorization": f"Bearer {login.json()['access_token']}"}

    assert api_client.get("/api/v1/bi/dashboards", headers=hdrs).status_code == 200
    assert api_client.get("/api/v1/admin/diagnostics", headers=hdrs).status_code == 403
    assert api_client.get("/api/v1/users", headers=hdrs).status_code == 403
    assert api_client.get("/api/v1/datasets/nonexistent-id/preview", headers=hdrs).status_code == 404
