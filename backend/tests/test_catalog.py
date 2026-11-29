"""Catalogue tests: categories, products and product variants."""

from backend.tests.factories import (
    category_payload,
    product_payload,
    variant_payload,
)


def _create_product(client, headers, **overrides):
    response = client.post(
        "/products/",
        json=product_payload(**overrides),
        headers=headers,
    )

    assert response.status_code == 201

    return response.json()


def test_admin_creates_category(client, admin_headers):
    response = client.post(
        "/categories/",
        json=category_payload(),
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["slug"].startswith("test-category-")


def test_customer_cannot_create_category(client, customer_headers):
    response = client.post(
        "/categories/",
        json=category_payload(),
        headers=customer_headers,
    )

    assert response.status_code == 403


def test_anonymous_cannot_create_category(client):
    response = client.post("/categories/", json=category_payload())

    assert response.status_code == 401


def test_duplicate_category_slug_conflicts(client, admin_headers):
    payload = category_payload()

    assert (
        client.post("/categories/", json=payload, headers=admin_headers).status_code
        == 201
    )
    assert (
        client.post("/categories/", json=payload, headers=admin_headers).status_code
        == 409
    )


def test_create_product_with_variant_options(client, admin_headers):
    payload = product_payload(
        options=[
            {"name": "رنگ فریم", "values": ["مشکی", "طلایی"]},
            {"name": "اندازه", "values": ["کوچک", "بزرگ"]},
        ]
    )

    response = client.post("/products/", json=payload, headers=admin_headers)

    assert response.status_code == 201

    body = response.json()

    assert body["options"][0]["name"] == "رنگ فریم"
    assert body["sku"] == payload["sku"]


def test_duplicate_option_names_are_rejected(client, admin_headers):
    payload = product_payload(
        options=[
            {"name": "رنگ", "values": ["مشکی"]},
            {"name": "رنگ", "values": ["طلایی"]},
        ]
    )

    response = client.post("/products/", json=payload, headers=admin_headers)

    assert response.status_code == 422


def test_sale_price_above_price_is_rejected(client, admin_headers):
    payload = product_payload(sale_price="9000000.00")

    response = client.post("/products/", json=payload, headers=admin_headers)

    assert response.status_code == 422


def test_product_list_is_paginated(client, admin_headers):
    for _ in range(3):
        _create_product(client, admin_headers)

    response = client.get("/products/", params={"page": 1, "page_size": 2})

    assert response.status_code == 200

    body = response.json()

    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["pages"] == 2


def test_search_narrows_the_product_list(client, admin_headers):
    _create_product(client, admin_headers, name="فریم خاص آفتابی")
    _create_product(client, admin_headers)

    response = client.get("/products/", params={"q": "آفتابی"})

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_inactive_product_is_hidden_from_the_public(client, admin_headers):
    _create_product(client, admin_headers, is_active=False)

    assert client.get("/products/").json()["total"] == 0

    forbidden = client.get("/products/", params={"include_inactive": True})

    assert forbidden.status_code == 403

    admin_view = client.get(
        "/products/",
        params={"include_inactive": True},
        headers=admin_headers,
    )

    assert admin_view.status_code == 200
    assert admin_view.json()["total"] == 1


def test_product_detail_by_slug_includes_variants(client, admin_headers):
    product = _create_product(client, admin_headers)

    variant = client.post(
        f"/products/{product['id']}/variants",
        json=variant_payload(),
        headers=admin_headers,
    )

    assert variant.status_code == 201

    detail = client.get(f"/products/slug/{product['slug']}")

    assert detail.status_code == 200
    assert len(detail.json()["variants"]) == 1


def test_variant_crud(client, admin_headers):
    product = _create_product(client, admin_headers)

    created = client.post(
        f"/products/{product['id']}/variants",
        json=variant_payload(),
        headers=admin_headers,
    )

    assert created.status_code == 201

    variant_id = created.json()["id"]

    patched = client.patch(
        f"/variants/{variant_id}",
        json={"stock_quantity": 9},
        headers=admin_headers,
    )

    assert patched.status_code == 200
    assert patched.json()["stock_quantity"] == 9

    listed = client.get(f"/products/{product['id']}/variants")

    assert len(listed.json()) == 1

    assert (
        client.delete(f"/variants/{variant_id}", headers=admin_headers).status_code
        == 204
    )
    assert client.get(f"/products/{product['id']}/variants").json() == []


def test_variant_sku_must_be_unique(client, admin_headers):
    product = _create_product(client, admin_headers)
    payload = variant_payload()

    first = client.post(
        f"/products/{product['id']}/variants",
        json=payload,
        headers=admin_headers,
    )
    second = client.post(
        f"/products/{product['id']}/variants",
        json=payload,
        headers=admin_headers,
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_variant_sale_price_is_validated(client, admin_headers):
    product = _create_product(client, admin_headers)

    response = client.post(
        f"/products/{product['id']}/variants",
        json=variant_payload(sale_price="9999999.00"),
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_inactive_variant_is_hidden_from_the_public(client, admin_headers):
    product = _create_product(client, admin_headers)

    client.post(
        f"/products/{product['id']}/variants",
        json=variant_payload(is_active=False),
        headers=admin_headers,
    )

    assert client.get(f"/products/{product['id']}/variants").json() == []
    assert (
        client.get(
            f"/products/{product['id']}/variants",
            params={"include_inactive": True},
        ).status_code
        == 403
    )


def test_product_update_and_delete(client, admin_headers):
    product = _create_product(client, admin_headers)

    patched = client.patch(
        f"/products/{product['id']}",
        json={"price": "3000000.00", "is_featured": True},
        headers=admin_headers,
    )

    assert patched.status_code == 200
    assert patched.json()["is_featured"] is True

    assert (
        client.delete(f"/products/{product['id']}", headers=admin_headers).status_code
        == 204
    )
    assert client.get(f"/products/{product['id']}").status_code == 404


def test_missing_product_returns_404(client):
    assert client.get("/products/slug/does-not-exist").status_code == 404
