"""Role-based access control tests."""

from backend.tests.factories import product_payload


def test_anonymous_cannot_reach_the_panel(client):
    assert client.get("/admin/users").status_code == 401


def test_customer_cannot_reach_the_panel(client, customer_headers):
    assert client.get("/admin/users", headers=customer_headers).status_code == 403
    assert client.get("/admin/roles", headers=customer_headers).status_code == 403
    assert client.get("/admin/permissions", headers=customer_headers).status_code == 403


def test_admin_can_reach_the_panel(client, admin_headers, admin_user):
    response = client.get("/admin/users", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_custom_role_grants_only_its_own_permissions(client, admin_headers):
    role_response = client.post(
        "/admin/roles",
        json={
            "name": "catalog-editor",
            "title": "ویرایشگر کاتالوگ",
            "permissions": ["products:read", "products:write"],
        },
        headers=admin_headers,
    )

    assert role_response.status_code == 201

    role_id = role_response.json()["id"]

    user_response = client.post(
        "/admin/users",
        json={
            "full_name": "ویرایشگر کاتالوگ",
            "email": "editor@example.com",
            "password": "EditorPass123",
            "role_id": role_id,
        },
        headers=admin_headers,
    )

    assert user_response.status_code == 201
    assert user_response.json()["is_superuser"] is False

    login = client.post(
        "/auth/login",
        json={"identifier": "editor@example.com", "password": "EditorPass123"},
    )

    assert login.status_code == 200

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    allowed = client.post(
        "/products/",
        json=product_payload(),
        headers=headers,
    )

    assert allowed.status_code == 201

    denied = client.get("/admin/users", headers=headers)

    assert denied.status_code == 403


def test_superuser_flag_cannot_be_granted_by_a_non_superuser(client, admin_headers):
    """A user-admin role may manage users but must not mint a superuser."""
    role_id = client.post(
        "/admin/roles",
        json={
            "name": "user-admin",
            "title": "مدیر کاربران",
            "permissions": ["users:read", "users:write"],
        },
        headers=admin_headers,
    ).json()["id"]

    client.post(
        "/admin/users",
        json={
            "full_name": "مدیر کاربران",
            "email": "useradmin@example.com",
            "password": "UserAdminPass123",
            "role_id": role_id,
        },
        headers=admin_headers,
    )

    login = client.post(
        "/auth/login",
        json={"identifier": "useradmin@example.com", "password": "UserAdminPass123"},
    )

    assert login.status_code == 200

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = client.post(
        "/admin/users",
        json={
            "full_name": "مدیر جعلی",
            "email": "fake-admin@example.com",
            "password": "FakePass12345",
            "role_id": role_id,
            "is_superuser": True,
        },
        headers=headers,
    )

    assert response.status_code == 403


def test_deactivated_user_loses_access_immediately(
    client,
    admin_headers,
    roles,
    make_user,
    headers_for,
):
    support = make_user(roles["support"], email="support@example.com")
    support_headers = headers_for(support)

    assert client.get("/auth/me", headers=support_headers).status_code == 200

    response = client.patch(
        f"/admin/users/{support.id}",
        json={"is_active": False},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert client.get("/auth/me", headers=support_headers).status_code == 401


def test_admin_cannot_deactivate_themselves(client, admin_headers, admin_user):
    response = client.patch(
        f"/admin/users/{admin_user.id}",
        json={"is_active": False},
        headers=admin_headers,
    )

    assert response.status_code == 400
