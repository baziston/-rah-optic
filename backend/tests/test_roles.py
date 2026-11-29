"""Role management tests."""

def test_permission_catalog_is_listed(client, admin_headers):
    response = client.get("/admin/permissions", headers=admin_headers)

    assert response.status_code == 200

    codes = {item["code"] for item in response.json()}

    assert "products:write" in codes
    assert "orders:read" in codes
    assert all(item["label"] for item in response.json())


def test_role_crud(client, admin_headers):
    created = client.post(
        "/admin/roles",
        json={
            "name": "warehouse",
            "title": "مدیر انبار",
            "permissions": ["products:read"],
        },
        headers=admin_headers,
    )

    assert created.status_code == 201

    role_id = created.json()["id"]

    patched = client.patch(
        f"/admin/roles/{role_id}",
        json={
            "title": "سرپرست انبار",
            "permissions": ["products:read", "products:write"],
        },
        headers=admin_headers,
    )

    assert patched.status_code == 200
    assert patched.json()["title"] == "سرپرست انبار"
    assert "products:write" in patched.json()["permissions"]

    assert (
        client.delete(f"/admin/roles/{role_id}", headers=admin_headers).status_code
        == 204
    )


def test_unknown_permission_code_is_rejected(client, admin_headers):
    response = client.post(
        "/admin/roles",
        json={
            "name": "broken",
            "title": "نقش خراب",
            "permissions": ["products:destroy"],
        },
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_duplicate_role_name_conflicts(client, admin_headers):
    payload = {"name": "duplicated", "title": "تکراری", "permissions": []}

    assert client.post("/admin/roles", json=payload, headers=admin_headers).status_code == 201
    assert client.post("/admin/roles", json=payload, headers=admin_headers).status_code == 409


def test_system_role_cannot_be_deleted(client, admin_headers, roles):
    response = client.delete(
        f"/admin/roles/{roles['admin'].id}",
        headers=admin_headers,
    )

    assert response.status_code == 409


def test_role_with_users_cannot_be_deleted(client, admin_headers):
    role_id = client.post(
        "/admin/roles",
        json={"name": "temporary", "title": "نقش موقت", "permissions": []},
        headers=admin_headers,
    ).json()["id"]

    client.post(
        "/admin/users",
        json={
            "full_name": "کاربر موقت",
            "email": "temp@example.com",
            "password": "TempPass123",
            "role_id": role_id,
        },
        headers=admin_headers,
    )

    response = client.delete(f"/admin/roles/{role_id}", headers=admin_headers)

    assert response.status_code == 409
