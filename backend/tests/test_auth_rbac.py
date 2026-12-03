from datetime import timedelta

from fastapi.testclient import TestClient
import pytest

from app import main
from app.auth import routes as auth_routes
from app.auth.security import create_access_token, hash_password, verify_password
from app.config import BACKEND_DIR, Settings
from app.database import connection, repository


class FakeUserCollection:
    def __init__(self, initial_users=None):
        self.records = list(initial_users or [])
        self.indexes = []

    def create_index(self, keys, **kwargs):
        self.indexes.append((keys, kwargs))

    def find_one(self, query):
        for record in self.records:
            if all(record.get(k) == v for k, v in query.items()):
                return record.copy()
        return None

    def find(self, query):
        return [
            record.copy()
            for record in self.records
            if all(record.get(k) == v for k, v in query.items())
        ]

    def insert_one(self, document):
        self.records.append(document.copy())

    def update_one(self, query, update):
        updates = update.get("$set", {})
        for record in self.records:
            if all(record.get(k) == v for k, v in query.items()):
                record.update(updates)
                break


class FakeResearchCollection:
    def __init__(self, initial_runs=None):
        self.records = list(initial_runs or [])

    def create_index(self, keys, **kwargs):
        pass

    def find(self, query):
        matched = [
            r.copy()
            for r in self.records
            if all(r.get(k) == v for k, v in query.items())
        ]

        class _Cursor:
            def __init__(self, items):
                self.items = items

            def sort(self, field, direction):
                self.items.sort(key=lambda x: x.get(field) or "", reverse=(direction == -1))
                return self

            def limit(self, count):
                self.items = self.items[:count]
                return self

            def __iter__(self):
                return iter(self.items)

        return _Cursor(matched)

    def find_one(self, query):
        for r in self.records:
            if all(r.get(k) == v for k, v in query.items()):
                return r.copy()
        return None

    def update_one(self, query, update):
        updates = update.get("$set", {})
        for r in self.records:
            if all(r.get(k) == v for k, v in query.items()):
                r.update(updates)
                break


def _setup_fake_db(monkeypatch, extra_runs=None):
    auth_routes._login_attempts.clear()
    users = FakeUserCollection([
        {
            "name": "Admin User",
            "email": "admin@impactlens.ai",
            "password": hash_password("AdminPass123!"),
            "role": "admin",
            "is_active": True,
        },
        {
            "name": "Analyst User",
            "email": "analyst@impactlens.ai",
            "password": hash_password("AnalystPass123!"),
            "role": "analyst",
            "is_active": True,
        },
        {
            "name": "Viewer User",
            "email": "viewer@impactlens.ai",
            "password": hash_password("ViewerPass123!"),
            "role": "viewer",
            "is_active": True,
        },
        {
            "name": "Disabled User",
            "email": "disabled@impactlens.ai",
            "password": hash_password("DisabledPass123!"),
            "role": "analyst",
            "is_active": False,
        },
    ])
    runs = FakeResearchCollection(extra_runs)
    fake_db = {"users": users, "research_runs": runs}
    monkeypatch.setattr(main, "connect_database", lambda: True)
    monkeypatch.setattr(main, "close_database", lambda: None)
    monkeypatch.setattr(connection, "database", fake_db)
    monkeypatch.setattr(repository, "get_database", lambda: fake_db)
    return users, runs


def _login(client, email, password):
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_verify_password_handles_malformed_hash():
    assert verify_password("secret123", "not-a-bcrypt-hash") is False
    assert verify_password("", "not-a-bcrypt-hash") is False


def test_config_resolves_backend_env_file():
    assert Settings.model_config["env_file"] == str(BACKEND_DIR / ".env")


def test_login_all_roles_and_invalid_credentials(monkeypatch):
    _setup_fake_db(monkeypatch)

    with TestClient(main.app) as client:
        for email, password, expected_role in [
            ("ADMIN@impactlens.ai", "AdminPass123!", "admin"),
            ("analyst@impactlens.ai", "AnalystPass123!", "analyst"),
            ("viewer@impactlens.ai", "ViewerPass123!", "viewer"),
        ]:
            resp = client.post("/api/auth/login", json={"email": email, "password": password})
            assert resp.status_code == 200
            body = resp.json()
            assert body["token_type"] == "bearer"
            assert body["user"]["role"] == expected_role

        wrong_pw = client.post(
            "/api/auth/login",
            json={"email": "analyst@impactlens.ai", "password": "WrongPassword!"},
        )
        assert wrong_pw.status_code == 401

        unknown = client.post(
            "/api/auth/login",
            json={"email": "nobody@impactlens.ai", "password": "SomePassword!"},
        )
        assert unknown.status_code == 401

        inactive = client.post(
            "/api/auth/login",
            json={"email": "disabled@impactlens.ai", "password": "DisabledPass123!"},
        )
        assert inactive.status_code == 403


def test_login_returns_503_when_database_unavailable(monkeypatch):
    monkeypatch.setattr(main, "connect_database", lambda: False)
    monkeypatch.setattr(main, "close_database", lambda: None)
    monkeypatch.setattr(connection, "database", None)

    with TestClient(main.app) as client:
        resp = client.post(
            "/api/auth/login",
            json={"email": "admin@impactlens.ai", "password": "AdminPass123!"},
        )
        assert resp.status_code == 503


def test_register_creates_viewer_only_and_rejects_duplicate(monkeypatch):
    _setup_fake_db(monkeypatch)

    with TestClient(main.app) as client:
        resp = client.post(
            "/api/auth/register",
            json={
                "name": "New Member",
                "email": "new@impactlens.ai",
                "password": "StrongPassword123!",
                "role": "admin",
            },
        )
        assert resp.status_code == 201
        assert resp.json()["role"] == "viewer"

        dup = client.post(
            "/api/auth/register",
            json={
                "name": "Duplicate",
                "email": "new@impactlens.ai",
                "password": "StrongPassword123!",
            },
        )
        assert dup.status_code == 409


def test_auth_me_logout_and_token_errors(monkeypatch):
    _setup_fake_db(monkeypatch)

    with TestClient(main.app) as client:
        token = _login(client, "analyst@impactlens.ai", "AnalystPass123!")

        me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == "analyst@impactlens.ai"
        assert me_resp.json()["role"] == "analyst"

        logout_resp = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
        assert logout_resp.status_code == 200

        assert client.get("/api/auth/me").status_code == 401
        assert client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        ).status_code == 401

        expired_token = create_access_token(
            {"sub": "analyst@impactlens.ai", "role": "analyst"},
            expires_delta=timedelta(minutes=-5),
        )
        assert client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        ).status_code == 401

        disabled_token = create_access_token({"sub": "disabled@impactlens.ai", "role": "analyst"})
        assert client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {disabled_token}"},
        ).status_code == 403


def test_rbac_permission_matrix(monkeypatch):
    _setup_fake_db(monkeypatch)

    with TestClient(main.app) as client:
        admin_tok = _login(client, "admin@impactlens.ai", "AdminPass123!")
        analyst_tok = _login(client, "analyst@impactlens.ai", "AnalystPass123!")
        viewer_tok = _login(client, "viewer@impactlens.ai", "ViewerPass123!")

        # Unauthenticated -> 401
        for path in [
            "/api/admin/dashboard",
            "/api/admin/users",
            "/api/analyst/dashboard",
            "/api/viewer/dashboard",
            "/api/viewer/reports",
            "/api/research/",
        ]:
            assert client.get(path).status_code == 401

        # Admin -> 200 across all role dashboards
        assert client.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
        assert client.get("/api/analyst/dashboard", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
        assert client.get("/api/viewer/dashboard", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
        assert client.get("/api/research/", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200

        # Analyst -> 403 admin, 200 analyst/viewer/research
        assert client.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 403
        assert client.get("/api/admin/users", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 403
        assert client.get("/api/analyst/dashboard", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 200
        assert client.get("/api/viewer/dashboard", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 200
        assert client.get("/api/research/", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 200

        # Viewer -> 403 admin/analyst/research, 200 viewer
        assert client.get("/api/admin/dashboard", headers={"Authorization": f"Bearer {viewer_tok}"}).status_code == 403
        assert client.get("/api/admin/users", headers={"Authorization": f"Bearer {viewer_tok}"}).status_code == 403
        assert client.get("/api/analyst/dashboard", headers={"Authorization": f"Bearer {viewer_tok}"}).status_code == 403
        assert client.get("/api/research/", headers={"Authorization": f"Bearer {viewer_tok}"}).status_code == 403
        assert client.post(
            "/api/research/run",
            json={"question": "Should viewer be blocked?"},
            headers={"Authorization": f"Bearer {viewer_tok}"},
        ).status_code == 403
        assert client.get("/api/viewer/dashboard", headers={"Authorization": f"Bearer {viewer_tok}"}).status_code == 200
        assert client.get("/api/viewer/reports", headers={"Authorization": f"Bearer {viewer_tok}"}).status_code == 200


def test_admin_user_management_and_self_protection(monkeypatch):
    _setup_fake_db(monkeypatch)

    with TestClient(main.app) as client:
        admin_tok = _login(client, "admin@impactlens.ai", "AdminPass123!")
        headers = {"Authorization": f"Bearer {admin_tok}"}

        users_resp = client.get("/api/admin/users", headers=headers)
        assert users_resp.status_code == 200
        assert all("password" not in u for u in users_resp.json())

        create_resp = client.post(
            "/api/admin/users",
            json={
                "name": "Lead Analyst",
                "email": "lead@impactlens.ai",
                "password": "LeadPassword123!",
                "role": "Analyst",
            },
            headers=headers,
        )
        assert create_resp.status_code == 201
        assert create_resp.json()["role"] == "analyst"

        update_resp = client.patch(
            "/api/admin/users/lead@impactlens.ai",
            json={"role": "viewer", "is_active": False},
            headers=headers,
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["role"] == "viewer"
        assert update_resp.json()["is_active"] is False

        self_demote = client.patch(
            "/api/admin/users/admin@impactlens.ai",
            json={"role": "viewer"},
            headers=headers,
        )
        assert self_demote.status_code == 400


def test_viewer_sees_only_shared_reports(monkeypatch):
    runs = [
        {
            "research_id": "run-private",
            "user_email": "analyst@impactlens.ai",
            "user_role": "analyst",
            "question": "Private strategy analysis",
            "status": "completed",
            "visibility": "private",
            "final_report": "Confidential",
        },
        {
            "research_id": "run-shared",
            "user_email": "analyst@impactlens.ai",
            "user_role": "analyst",
            "question": "Public renewable trends",
            "status": "completed",
            "visibility": "shared",
            "final_report": "Published report",
        },
    ]
    _setup_fake_db(monkeypatch, extra_runs=runs)

    with TestClient(main.app) as client:
        analyst_tok = _login(client, "analyst@impactlens.ai", "AnalystPass123!")
        viewer_tok = _login(client, "viewer@impactlens.ai", "ViewerPass123!")

        reports_resp = client.get(
            "/api/viewer/reports",
            headers={"Authorization": f"Bearer {viewer_tok}"},
        )
        assert reports_resp.status_code == 200
        assert reports_resp.json()["total"] == 1
        assert reports_resp.json()["reports"][0]["research_id"] == "run-shared"

        assert client.get(
            "/api/viewer/reports/run-private",
            headers={"Authorization": f"Bearer {viewer_tok}"},
        ).status_code == 404

        assert client.get(
            "/api/viewer/reports/run-shared",
            headers={"Authorization": f"Bearer {viewer_tok}"},
        ).status_code == 200

        # Analyst shares the private run, then Viewer can access it
        share_resp = client.patch(
            "/api/research/run-private/visibility",
            json={"visibility": "shared"},
            headers={"Authorization": f"Bearer {analyst_tok}"},
        )
        assert share_resp.status_code == 200
        assert share_resp.json()["visibility"] == "shared"

        assert client.get(
            "/api/viewer/reports/run-private",
            headers={"Authorization": f"Bearer {viewer_tok}"},
        ).status_code == 200
