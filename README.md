# Rah Optic — فروشگاه اینترنتی عینک و محصولات اپتیکی

مخزن شامل دو بخش است:

- `backend/` — API با FastAPI، SQLAlchemy 2، PostgreSQL، Alembic و Pytest
- ریشه مخزن — فرانت‌اند فعلی (`index.html`، `admin.html`، `app.js`، `pages.js`، `styles.css`)

> **وضعیت:** فرانت‌اند موجود هنوز نسخه نمایشی است و داده‌ها را در حافظه مرورگر نگه می‌دارد.
> زیرساخت بک‌اند و لایه امنیتی آماده شده‌اند؛ اتصال فرانت‌اند به API در مرحله بعد انجام می‌شود.
> وضعیت دقیق و نقشه راه در [docs/STATUS.md](docs/STATUS.md) آمده است.

## پیش‌نیازها

- Python 3.13
- PostgreSQL 18 (در حال اجرا)
- ویندوز با PowerShell

## راه‌اندازی محیط توسعه (PowerShell)

از ریشه مخزن اجرا کنید:

```powershell
cd C:\Projects\rah-optic\rah_optic_mvp

# ۱) محیط مجازی
.\.venv\Scripts\Activate.ps1

# ۲) وابستگی‌ها
pip install -r requirements.txt

# ۳) تنظیمات محیطی
Copy-Item .env.example .env
notepad .env    # DATABASE_URL و مقادیر دیگر را جایگزین کنید
```

در `.env` مقدار `DATABASE_URL` باید به پایگاه داده واقعی اشاره کند:

```
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/rah_optic
```

```powershell
# ۴) مهاجرت‌های پایگاه داده
alembic upgrade head

# ۵) اجرای سرور
uvicorn backend.app.main:app --reload
```

مستندات تعاملی API: <http://127.0.0.1:8000/docs>

## ساخت حساب مدیر

نوشتن و حذف محصول بدون دسترسی `products:write` ممکن نیست، پس پیش از استفاده از پنل یک حساب مدیر بسازید:

```powershell
python -m backend.scripts.create_admin --email admin@example.com --full-name "مدیر راه اپتیک"
```

گذرواژه در ترمینال پرسیده می‌شود و در تاریخچه شل ذخیره نمی‌شود.

سپس در Swagger روی **Authorize** بزنید و توکن دریافتی از `POST /auth/login` را وارد کنید.

## تست‌ها

```powershell
python -m pytest
```

اگر `TEST_DATABASE_URL` تنظیم نشده باشد، نام پایگاه داده `DATABASE_URL` با پسوند `_test` استفاده و در صورت نبود ساخته می‌شود. این پایگاه داده در هر اجرای تست پاک و بازسازی می‌شود.

## مستندات

| فایل | موضوع |
| --- | --- |
| [docs/STATUS.md](docs/STATUS.md) | وضعیت واقعی پروژه، نقشه راه و درصد پیشرفت |
| [docs/AUTH.md](docs/AUTH.md) | احراز هویت، نقش‌ها، کدهای دسترسی و نمونه درخواست‌ها |
| [docs/TESTING.md](docs/TESTING.md) | اجرای تست‌ها و سناریوهای پوشش‌داده‌شده |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | تنظیمات محیطی، مهاجرت و پشتیبان‌گیری |

## اصول کار روی این پروژه

- هیچ رمز، کلید یا اطلاعات محرمانه‌ای در کد و مخزن قرار نمی‌گیرد؛ فقط `.env.example` ثبت می‌شود.
- تغییرات پایگاه داده فقط با Alembic انجام می‌شود.
- بررسی دسترسی همیشه در بک‌اند انجام می‌شود؛ پنهان‌کردن دکمه در فرانت‌اند امنیت نیست.
