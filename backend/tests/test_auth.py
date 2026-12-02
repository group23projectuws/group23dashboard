import jwt

from app.config import settings
from app.security import create_token


def test_register_creates_analyst(client):
    r = client.post("/api/auth/register", json={"email": "New@G23.test", "password": "longenough1"})
    assert r.status_code == 201 and r.json()["role"] == "analyst" and r.json()["email"] == "new@g23.test"
    assert "password" not in r.text


def test_register_cannot_choose_role(client):
    r = client.post("/api/auth/register", json={"email": "x@g23.test", "password": "longenough1", "role": "admin"})
    assert r.json()["role"] == "analyst"


def test_register_duplicate_email(client):
    r = client.post("/api/auth/register", json={"email": "admin@g23.test", "password": "longenough1"})
    assert r.status_code == 409


def test_register_weak_input(client):
    assert client.post("/api/auth/register", json={"email": "a@b.co", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "not-an-email", "password": "longenough1"}).status_code == 422


def test_login_success_returns_role(client):
    r = client.post("/api/auth/login", data={"username": "admin@g23.test", "password": "adminpass1"})
    assert r.status_code == 200 and r.json()["role"] == "admin" and r.json()["access_token"]


def test_login_wrong_password_and_unknown_user(client):
    assert client.post("/api/auth/login", data={"username": "admin@g23.test", "password": "bad"}).status_code == 401
    assert client.post("/api/auth/login", data={"username": "nobody@g23.test", "password": "bad"}).status_code == 401


def test_passwords_are_hashed(db):
    from app.models import User
    assert db.query(User).filter_by(email="admin@g23.test").one().password_hash != "adminpass1"


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_token(client, analyst):
    assert client.get("/api/auth/me", headers=analyst).json()["email"] == "analyst@g23.test"


def test_garbage_token_rejected(client):
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_token_signed_with_wrong_key_rejected(client):
    forged = jwt.encode({"sub": "1", "role": "admin"}, "wrong-key-wrong-key-wrong-key-12345", "HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_expired_token_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "jwt_expire_minutes", -1)
    token = create_token(1, "admin")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_analyst_cannot_change_roles(client, analyst):
    assert client.put("/api/auth/users/1/role?role=admin", headers=analyst).status_code == 403


def test_admin_can_change_roles_and_it_applies_immediately(client, admin, analyst):
    assert client.put("/api/auth/users/2/role?role=admin", headers=admin).json()["role"] == "admin"
    # Same old analyst token now has admin rights, because role is read from the database.
    assert client.put("/api/auth/users/1/role?role=analyst", headers=analyst).status_code == 200


def test_invalid_role_value_rejected(client, admin):
    assert client.put("/api/auth/users/2/role?role=superuser", headers=admin).status_code == 422


def test_only_admin_can_list_users_and_no_password_leaks(client, admin, analyst):
    assert client.get("/api/auth/users", headers=analyst).status_code == 403
    assert client.get("/api/auth/users").status_code == 401
    r = client.get("/api/auth/users", headers=admin)
    assert r.status_code == 200 and {u["email"] for u in r.json()} == {"admin@g23.test", "analyst@g23.test"}
    assert "password" not in r.text


def test_cannot_demote_the_last_admin(client, admin):
    me = client.get("/api/auth/me", headers=admin).json()["id"]
    r = client.put(f"/api/auth/users/{me}/role?role=analyst", headers=admin)
    assert r.status_code == 409 and r.json()["detail"] == "Cannot demote the last admin"
    assert client.get("/api/auth/me", headers=admin).json()["role"] == "admin"


def test_can_demote_an_admin_when_another_remains(client, admin, analyst):
    other = client.get("/api/auth/me", headers=analyst).json()["id"]
    assert client.put(f"/api/auth/users/{other}/role?role=admin", headers=admin).status_code == 200
    me = client.get("/api/auth/me", headers=admin).json()["id"]
    assert client.put(f"/api/auth/users/{me}/role?role=analyst", headers=analyst).status_code == 200
