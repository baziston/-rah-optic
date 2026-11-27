"""Helpers that build request payloads for the API tests."""

from typing import Any

_counter = {"value": 0}


def unique_suffix() -> str:
    _counter["value"] += 1

    return str(_counter["value"])


def product_payload(**overrides: Any) -> dict[str, Any]:
    suffix = unique_suffix()

    payload: dict[str, Any] = {
        "name": f"فریم آزمایشی {suffix}",
        "slug": f"test-frame-{suffix}",
        "sku": f"TEST-FRAME-{suffix}",
        "price": "2500000.00",
        "stock_quantity": 5,
        "is_active": True,
    }

    payload.update(overrides)

    return payload


def variant_payload(**overrides: Any) -> dict[str, Any]:
    suffix = unique_suffix()

    payload: dict[str, Any] = {
        "sku": f"TEST-VAR-{suffix}",
        "name": f"تنوع آزمایشی {suffix}",
        "price": "2600000.00",
        "stock_quantity": 3,
        "attributes": {"رنگ": "مشکی"},
    }

    payload.update(overrides)

    return payload


def category_payload(**overrides: Any) -> dict[str, Any]:
    suffix = unique_suffix()

    payload: dict[str, Any] = {
        "name": f"دسته آزمایشی {suffix}",
        "slug": f"test-category-{suffix}",
    }

    payload.update(overrides)

    return payload
