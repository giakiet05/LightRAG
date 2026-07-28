import sys
from types import SimpleNamespace
import pytest
from fastapi import FastAPI, Depends, status
from fastapi.testclient import TestClient


@pytest.fixture
def rbac_app(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["lightrag-server"])
    from lightrag.api import config
    mock_args = SimpleNamespace(
        token_secret="test-jwt-secret",
        jwt_algorithm="HS256",
        token_expire_hours=48,
        guest_token_expire_hours=24,
        auth_accounts="admin:admin_pass,user1:user_pass",
        lightrag_api_key="test_api_key",
        whitelist_paths="",
        token_auto_renew=False,
    )
    monkeypatch.setattr(config, "global_args", mock_args)
    
    from lightrag.api.utils_api import get_required_role_dependency, get_combined_auth_dependency
    from lightrag.api.auth import auth_handler

    app = FastAPI()
    admin_auth = get_required_role_dependency(["admin"], api_key="test_api_key")
    user_auth = get_combined_auth_dependency(api_key="test_api_key")

    @app.post("/admin-only", dependencies=[Depends(admin_auth)])
    def admin_endpoint():
        return {"status": "success"}

    @app.get("/user-accessible", dependencies=[Depends(user_auth)])
    def user_endpoint():
        return {"status": "success"}

    return app, auth_handler


def test_rbac_admin_and_user_roles(rbac_app):
    app, auth_handler = rbac_app
    client = TestClient(app)

    # Create admin and user tokens
    admin_token = auth_handler.create_token(username="admin", role="admin")
    user_token = auth_handler.create_token(username="user1", role="user")

    # 1. User token trying to access admin endpoint -> 403 Forbidden
    response = client.post(
        "/admin-only",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # 2. Admin token trying to access admin endpoint -> 200 OK
    response = client.post(
        "/admin-only",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == status.HTTP_200_OK

    # 3. User token accessing user-accessible endpoint -> 200 OK
    response = client.get(
        "/user-accessible",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert response.status_code == status.HTTP_200_OK
