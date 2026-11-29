"""Create a panel superuser.

Run from the repository root, with the virtual environment active:

    python -m backend.scripts.create_admin --email admin@example.com

The password is read from a prompt unless --password is given (avoid --password
on a shared machine: it lands in the shell history).
"""

import argparse
import getpass
import sys

from sqlalchemy import select

from backend.app.core.config import get_settings
from backend.app.core.permissions import ADMIN_ROLE_NAME
from backend.app.core.security import hash_password
from backend.app.db.session import SessionLocal
from backend.app.models.role import Role
from backend.app.models.user import User
from backend.app.services import auth as auth_service

settings = get_settings()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ایجاد حساب مدیر اصلی فروشگاه راه اپتیک",
    )
    parser.add_argument("--email", help="ایمیل مدیر")
    parser.add_argument("--phone", help="شماره موبایل مدیر (۰۹...)")
    parser.add_argument("--full-name", default="مدیر اصلی", help="نام کامل")
    parser.add_argument("--password", help="گذرواژه (در صورت خالی بودن پرسیده می‌شود)")
    parser.add_argument("--role", default=ADMIN_ROLE_NAME, help="نام نقش")
    parser.add_argument(
        "--no-superuser",
        action="store_true",
        help="دسترسی کامل ندهد؛ فقط نقش انتخاب‌شده را اختصاص دهد",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    email = auth_service.normalize_email(args.email)
    phone = auth_service.normalize_phone(args.phone) if args.phone else None

    if not email and not phone:
        print("حداقل یکی از --email یا --phone لازم است.", file=sys.stderr)

        return 2

    password = args.password or getpass.getpass("گذرواژه: ")

    if len(password) < settings.PASSWORD_MIN_LENGTH:
        print(
            f"گذرواژه باید حداقل {settings.PASSWORD_MIN_LENGTH} کاراکتر باشد.",
            file=sys.stderr,
        )

        return 2

    with SessionLocal() as db:
        role = db.scalar(select(Role).where(Role.name == args.role))

        if role is None:
            print(
                f"نقش «{args.role}» یافت نشد. ابتدا مهاجرت‌ها را اجرا کنید: alembic upgrade head",
                file=sys.stderr,
            )

            return 1

        existing = None

        if email:
            existing = db.scalar(select(User).where(User.email == email))

        if existing is None and phone:
            existing = db.scalar(select(User).where(User.phone == phone))

        if existing is not None:
            print("کاربری با این ایمیل یا شماره موبایل از قبل وجود دارد.", file=sys.stderr)

            return 1

        user = User(
            full_name=args.full_name.strip(),
            email=email,
            phone=phone,
            hashed_password=hash_password(password),
            role_id=role.id,
            is_active=True,
            is_verified=True,
            is_superuser=not args.no_superuser,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        print(f"حساب مدیر ساخته شد: {user.email or user.phone} (id={user.id})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
