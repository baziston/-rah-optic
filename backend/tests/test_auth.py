"""Authentication flow tests: register, login, logout, profile, sessions."""

PASSWORD = "CustomerPass123"

REGISTER_PAYLOAD = {
    "full_name": "سارا محمدی",
    "email": "sara@example.com",
    "password": PASSWORD,
}


def _register(client, **overrides):
    return client.post("/auth/register", json={**REGISTER_PAYLOAD, **overrides})


def _login(client, identifier: str, password: str = PASSWORD):
    return client.post(
        "/auth/login",
        json={"identifier": identifier, "password": password},
    )


def test_register_issues_a_customer_token(client, roles):
    response = _register(client)

    assert response.status_code == 201

    body = response.json()

    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "sara@example.com"
    assert body["user"]["role"]["name"] == "customer"
    assert body["user"]["is_superuser"] is False


def test_register_rejects_duplicate_email(client, roles):
    assert _register(client).status_code == 201
    assert _register(client).status_code == 409


def test_register_requires_email_or_phone(client, roles):
    response = client.post(
        "/auth/register",
        json={"full_name": "بی‌تماس", "password": PASSWORD},
    )

    assert response.status_code == 422


def test_register_accepts_persian_digits_phone(client, roles):
    response = _register(client, email=None, phone="۰۹۱۲۱۲۳۴۵۶۷")

    assert response.status_code == 201
    assert response.json()["user"]["phone"] == "09121234567"


def test_register_rejects_short_password(client, roles):
    response = _register(client, password="123")

    assert response.status_code == 422


def test_login_succeeds_with_email(client, roles):
    _register(client)

    response = _login(client, "sara@example.com")

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_succeeds_with_phone(client, roles):
    _register(client, email=None, phone="09121234567")

    response = _login(client, "09121234567")

    assert response.status_code == 200


def test_login_with_wrong_password_is_generic(client, roles):
    _register(client)

    response = _login(client, "sara@example.com", "WrongPass123")

    assert response.status_code == 401
    assert response.json()["detail"] == "نام کاربری یا گذرواژه نادرست است."


def test_login_with_unknown_account_is_generic(client, roles):
    response = _login(client, "nobody@example.com", PASSWORD)

    assert response.status_code == 401
    assert response.json()["detail"] == "نام کاربری یا گذرواژه نادرست است."


def test_me_requires_a_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_returns_the_signed_in_user(client, customer_headers):
    response = client.get("/auth/me", headers=customer_headers)

    assert response.status_code == 200
    assert response.json()["full_name"] == "مشتری آزمایشی"


def test_logout_revokes_the_token(client, customer_headers):
    assert client.post("/auth/logout", headers=customer_headers).status_code == 204
    assert client.get("/auth/me", headers=customer_headers).status_code == 401


def test_change_password_checks_the_current_password(client, customer_headers):
    response = client.post(
        "/auth/change-password",
        json={"current_password": "WrongPass123", "new_password": "NewPass12345"},
        headers=customer_headers,
    )

    assert response.status_code == 400


def test_change_password_signs_out_other_devices(client, roles):
    _register(client)

    token_a = _login(client, "sara@example.com").json()["access_token"]
    token_b = _login(client, "sara@example.com").json()["access_token"]

    response = client.post(
        "/auth/change-password",
        json={"current_password": PASSWORD, "new_password": "BrandNewPass123"},
        headers={"Authorization": f"Bearer {token_a}"},
    )

    assert response.status_code == 204
    assert (
        client.get("/auth/me", headers={"Authorization": f"Bearer {token_a}"}).status_code
        == 200
    )
    assert (
        client.get("/auth/me", headers={"Authorization": f"Bearer {token_b}"}).status_code
        == 401
    )
    assert _login(client, "sara@example.com", "BrandNewPass123").status_code == 200


def test_sessions_list_flags_the_current_session(client, customer_headers):
    response = client.get("/auth/sessions", headers=customer_headers)

    assert response.status_code == 200

    sessions = response.json()

    assert len(sessions) == 1
    assert sessions[0]["is_current"] is True


def test_profile_can_be_updated(client, customer_headers):
    response = client.patch(
        "/auth/me",
        json={"full_name": "نام تازه"},
        headers=customer_headers,
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "نام تازه"
