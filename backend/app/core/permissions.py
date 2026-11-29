"""Permission codes and default role definitions.

Permissions are plain strings stored in `roles.permissions` (JSON array), so new
permission codes can be added without a database migration and an admin can
re-tune what a role may do from the panel.

Every permission check must happen on the server; hiding a button in the
frontend is never an access control decision.
"""

from enum import StrEnum
from typing import Any


class Permission(StrEnum):
    PRODUCTS_READ = "products:read"
    PRODUCTS_WRITE = "products:write"

    CATEGORIES_READ = "categories:read"
    CATEGORIES_WRITE = "categories:write"

    VARIANTS_READ = "variants:read"
    VARIANTS_WRITE = "variants:write"

    ORDERS_READ = "orders:read"
    ORDERS_WRITE = "orders:write"

    CUSTOMERS_READ = "customers:read"
    CUSTOMERS_WRITE = "customers:write"

    USERS_READ = "users:read"
    USERS_WRITE = "users:write"

    ROLES_READ = "roles:read"
    ROLES_WRITE = "roles:write"

    CONTENT_READ = "content:read"
    CONTENT_WRITE = "content:write"

    REPORTS_READ = "reports:read"
    AUDIT_READ = "audit:read"


ALL_PERMISSIONS: tuple[str, ...] = tuple(permission.value for permission in Permission)

PERMISSION_LABELS: dict[str, str] = {
    Permission.PRODUCTS_READ.value: "مشاهده محصولات",
    Permission.PRODUCTS_WRITE.value: "ایجاد و ویرایش محصولات",
    Permission.CATEGORIES_READ.value: "مشاهده دسته‌بندی‌ها",
    Permission.CATEGORIES_WRITE.value: "ایجاد و ویرایش دسته‌بندی‌ها",
    Permission.VARIANTS_READ.value: "مشاهده تنوع محصولات",
    Permission.VARIANTS_WRITE.value: "ایجاد و ویرایش تنوع محصولات",
    Permission.ORDERS_READ.value: "مشاهده سفارش‌ها",
    Permission.ORDERS_WRITE.value: "مدیریت سفارش‌ها",
    Permission.CUSTOMERS_READ.value: "مشاهده مشتریان",
    Permission.CUSTOMERS_WRITE.value: "مدیریت مشتریان",
    Permission.USERS_READ.value: "مشاهده کاربران پنل",
    Permission.USERS_WRITE.value: "مدیریت کاربران پنل",
    Permission.ROLES_READ.value: "مشاهده نقش‌ها و دسترسی‌ها",
    Permission.ROLES_WRITE.value: "مدیریت نقش‌ها و دسترسی‌ها",
    Permission.CONTENT_READ.value: "مشاهده محتوای سایت",
    Permission.CONTENT_WRITE.value: "مدیریت محتوای سایت",
    Permission.REPORTS_READ.value: "مشاهده گزارش‌ها",
    Permission.AUDIT_READ.value: "مشاهده گزارش فعالیت کاربران",
}

# Roles created by the initial migration. Kept here as well so tests, the CLI
# seeding helper and future admin UI all use one source of truth.
ADMIN_PERMISSIONS: tuple[str, ...] = ALL_PERMISSIONS

MANAGER_PERMISSIONS: tuple[str, ...] = (
    Permission.PRODUCTS_READ.value,
    Permission.PRODUCTS_WRITE.value,
    Permission.CATEGORIES_READ.value,
    Permission.CATEGORIES_WRITE.value,
    Permission.VARIANTS_READ.value,
    Permission.VARIANTS_WRITE.value,
    Permission.ORDERS_READ.value,
    Permission.ORDERS_WRITE.value,
    Permission.CUSTOMERS_READ.value,
    Permission.CUSTOMERS_WRITE.value,
    Permission.CONTENT_READ.value,
    Permission.CONTENT_WRITE.value,
    Permission.REPORTS_READ.value,
)

SUPPORT_PERMISSIONS: tuple[str, ...] = (
    Permission.PRODUCTS_READ.value,
    Permission.CATEGORIES_READ.value,
    Permission.VARIANTS_READ.value,
    Permission.ORDERS_READ.value,
    Permission.ORDERS_WRITE.value,
    Permission.CUSTOMERS_READ.value,
    Permission.CUSTOMERS_WRITE.value,
)

CONTENT_PERMISSIONS: tuple[str, ...] = (
    Permission.PRODUCTS_READ.value,
    Permission.CATEGORIES_READ.value,
    Permission.CONTENT_READ.value,
    Permission.CONTENT_WRITE.value,
)

CUSTOMER_PERMISSIONS: tuple[str, ...] = ()

DEFAULT_ROLES: dict[str, dict[str, object]] = {
    "admin": {
        "title": "مدیر کل",
        "description": "دسترسی کامل به تمام بخش‌های پنل مدیریت",
        "permissions": ADMIN_PERMISSIONS,
        "is_system": True,
    },
    "manager": {
        "title": "مدیر فروشگاه",
        "description": "مدیریت محصولات، سفارش‌ها، مشتریان و محتوا",
        "permissions": MANAGER_PERMISSIONS,
        "is_system": True,
    },
    "support": {
        "title": "پشتیبانی",
        "description": "پیگیری سفارش‌ها و پاسخ به مشتریان",
        "permissions": SUPPORT_PERMISSIONS,
        "is_system": True,
    },
    "content": {
        "title": "مدیر محتوا",
        "description": "مدیریت صفحات، بنرها و اطلاعات سایت",
        "permissions": CONTENT_PERMISSIONS,
        "is_system": True,
    },
    "customer": {
        "title": "مشتری",
        "description": "حساب مشتری فروشگاه؛ بدون دسترسی به پنل مدیریت",
        "permissions": CUSTOMER_PERMISSIONS,
        "is_system": True,
    },
}

CUSTOMER_ROLE_NAME = "customer"
ADMIN_ROLE_NAME = "admin"


def normalize_permissions(values: list[str]) -> list[str]:
    """Validate and de-duplicate a permission list.

    Raises ValueError for unknown codes so a typo cannot silently grant nothing.
    """
    unknown = sorted({value for value in values if value not in ALL_PERMISSIONS})

    if unknown:
        raise ValueError(f"Unknown permission(s): {', '.join(unknown)}")

    return sorted(set(values))


def granted_permissions(user: Any) -> set[str]:
    """Return the effective permission set of a user."""
    if user is None:
        return set()

    if getattr(user, "is_superuser", False):
        return set(ALL_PERMISSIONS)

    role = getattr(user, "role", None)

    if role is None:
        return set()

    return set(role.permissions or [])


def has_permission(user: Any, *required: Permission) -> bool:
    """True when the user holds every one of `required`."""
    if user is None:
        return False

    if getattr(user, "is_superuser", False):
        return True

    granted = granted_permissions(user)

    return all(permission.value in granted for permission in required)


def missing_permissions(user: Any, *required: Permission) -> list[str]:
    granted = granted_permissions(user)

    return sorted(
        permission.value for permission in required if permission.value not in granted
    )
