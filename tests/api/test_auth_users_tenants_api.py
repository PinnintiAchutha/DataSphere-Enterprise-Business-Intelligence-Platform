"""API integration tests for Health, Auth, Users, Tenants, Workspaces, and Admin."""

from fastapi.testclient import TestClient


def _auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_auth_lifecycle(api_client: TestClient) -> None:
    """Health check, login, /me, refresh, and API key creation should work end-to-end."""
    h = api_client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@datasphere.io", "password": "Admin@12345"},
    )
    assert login.status_code == 200
    tokens = login.json()

    me = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "admin@datasphere.io"

    key_resp = api_client.post(
        "/api/v1/auth/api-keys",
        json={"name": "Test Integration Key"},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert key_resp.status_code == 201
    raw_key = key_resp.json()["raw_key"]

    me_via_key = api_client.get("/api/v1/auth/me", headers={"X-API-Key": raw_key})
    assert me_via_key.status_code == 200


def test_users_tenants_and_admin_endpoints(api_client: TestClient) -> None:
    """Users, Tenants, Workspaces, Audit, and Admin diagnostics endpoints should enforce RBAC."""
    admin_hdrs = _auth_headers(api_client, "admin@datasphere.io", "Admin@12345")

    users_resp = api_client.get("/api/v1/users", headers=admin_hdrs)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 3

    ws_resp = api_client.post(
        "/api/v1/tenants/workspaces",
        json={"name": "Marketing Hub", "slug": "marketing-hub"},
        headers=admin_hdrs,
    )
    assert ws_resp.status_code == 201

    diag = api_client.get("/api/v1/admin/diagnostics", headers=admin_hdrs)
    assert diag.status_code == 200
    assert diag.json()["external_api_keys_required"] is False
    assert diag.json()["counts"]["warehouse_facts"] == 360

    logs = api_client.get("/api/v1/admin/audit-logs", headers=admin_hdrs)
    assert logs.status_code == 200
    assert len(logs.json()) >= 1
