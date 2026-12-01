from app.core.security import create_access_token
from app.models import Role
from tests.conftest import PASSWORD


def test_health_is_public(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


class TestLogin:
    def test_login_success_returns_bearer_token(self, client, make_company, make_user, login):
        make_user(make_company(), "ana@a.test")
        response = login("ana@a.test")
        assert response.status_code == 200
        body = response.json()
        assert body["token_type"] == "bearer"
        assert body["access_token"]
        assert body["expires_in"] > 0

    def test_login_is_case_insensitive_for_email(self, client, make_company, make_user, login):
        make_user(make_company(), "ana@a.test")
        assert login("ANA@A.TEST").status_code == 200

    def test_wrong_password_is_401(self, client, make_company, make_user, login):
        make_user(make_company(), "ana@a.test")
        assert login("ana@a.test", "errada").status_code == 401

    def test_unknown_email_gets_same_error_as_wrong_password(
        self, client, make_company, make_user, login
    ):
        make_user(make_company(), "ana@a.test")
        wrong_password = login("ana@a.test", "errada")
        unknown_email = login("ninguem@a.test", PASSWORD)
        assert unknown_email.status_code == 401
        assert unknown_email.json() == wrong_password.json()

    def test_inactive_user_cannot_login(self, client, make_company, make_user, login):
        make_user(make_company(), "off@a.test", is_active=False)
        assert login("off@a.test").status_code == 401

    def test_oversized_password_is_rejected_by_validation(self, client):
        response = client.post(
            "/api/v1/auth/login", json={"email": "a@a.test", "password": "x" * 1000}
        )
        assert response.status_code == 422


class TestAuthentication:
    def test_me_without_token_is_401(self, client):
        assert client.get("/api/v1/auth/me").status_code == 401

    def test_me_with_garbage_token_is_401(self, client):
        response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer lixo"})
        assert response.status_code == 401

    def test_me_returns_current_user_without_password_hash(
        self, client, make_company, make_user, auth_headers
    ):
        company = make_company()
        make_user(company, "ana@a.test", Role.BUYER)
        response = client.get("/api/v1/auth/me", headers=auth_headers("ana@a.test"))
        assert response.status_code == 200
        body = response.json()
        assert body["email"] == "ana@a.test"
        assert body["role"] == "buyer"
        assert body["company_id"] == company.id
        assert "password_hash" not in body

    def test_token_of_deactivated_user_stops_working(
        self, client, db_session, make_company, make_user, auth_headers
    ):
        user = make_user(make_company(), "ana@a.test")
        headers = auth_headers("ana@a.test")
        user.is_active = False
        db_session.commit()
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    def test_token_signed_with_other_secret_is_401(self, client, make_company, make_user):
        user = make_user(make_company(), "ana@a.test")
        forged = create_access_token(str(user.id), "z" * 40, expires_minutes=5)
        response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
        assert response.status_code == 401


class TestAuthorization:
    def test_non_admin_cannot_list_users(self, client, make_company, make_user, auth_headers):
        make_user(make_company(), "req@a.test", Role.REQUESTER)
        response = client.get("/api/v1/users", headers=auth_headers("req@a.test"))
        assert response.status_code == 403

    def test_users_endpoint_requires_authentication(self, client):
        assert client.get("/api/v1/users").status_code == 401

    def test_admin_lists_only_users_from_own_company(
        self, client, make_company, make_user, auth_headers
    ):
        alfa = make_company("Alfa")
        beta = make_company("Beta")
        make_user(alfa, "admin@alfa.test", Role.ADMIN)
        make_user(alfa, "req@alfa.test", Role.REQUESTER)
        make_user(beta, "admin@beta.test", Role.ADMIN)
        make_user(beta, "segredo@beta.test", Role.BUYER)

        response = client.get("/api/v1/users", headers=auth_headers("admin@alfa.test"))

        assert response.status_code == 200
        emails = {u["email"] for u in response.json()}
        assert emails == {"admin@alfa.test", "req@alfa.test"}
        assert all(u["company_id"] == alfa.id for u in response.json())
