# سند معماری نرم‌افزار — Rah Optic

نسخه ۱.۰ — پیش‌نویس برای تأیید

---

## ۱. نمای کلان

```
                    ┌─────────────────────┐
                    │      مشتری          │
                    └──────────┬──────────┘
                               │ HTTPS
                    ┌──────────▼──────────┐
                    │  Next.js (App Router)│
                    │  فروشگاه + پنل مدیریت│
                    │  RTL / fa-IR / SSR   │
                    └──────────┬──────────┘
                               │ REST /api/v1 (JSON)
                    ┌──────────▼──────────────────────────┐
                    │        FastAPI — Modular Monolith    │
                    │  ┌────────────────────────────────┐  │
                    │  │ api (routers)                  │  │
                    │  │ schemas (Pydantic)             │  │
                    │  │ services (business logic)      │  │
                    │  │ repositories (data access)     │  │
                    │  │ models (SQLAlchemy)            │  │
                    │  └────────────────────────────────┘  │
                    └───┬──────────┬──────────┬────────────┘
                        │          │          │
              ┌─────────▼──┐  ┌────▼─────┐  ┌▼──────────────┐
              │ PostgreSQL │  │ Storage  │  │ External APIs │
              │            │  │ (فایل‌ها) │  │ پرداخت/پیامک  │
              └────────────┘  └──────────┘  └───────────────┘
```

سه تصمیم کلیدی:

1. **پنل مدیریت بخشی از همان Next.js app است** (مسیر `/admin`) نه پروژه جدا. مزیت: یک قرارداد API، یک کامپوننت مشترک، یک استقرار، هزینه نگهداری کمتر. مخفی‌سازی مسیر امنیت نیست؛ امنیت از RBAC سمت سرور می‌آید.
2. **بدون Redis / Celery در MVP.** کارهای غیرهمگام معدود هستند (ارسال پیامک، آزادسازی رزرو منقضی). این‌ها با جدول `outbox` و یک worker سبک زمان‌بندی‌شده در همان پروسه انجام می‌شوند. Redis تنها زمانی اضافه می‌شود که Rate Limit چندنمونه‌ای یا صف واقعی لازم شود.
3. **همه منطق تجاری در `services`.** Router فقط HTTP را می‌شناسد.

## ۲. ساختار پوشه Backend

```
backend/
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── main.py                     ← ساخت app، ثبت روترها، middleware
│   ├── core/
│   │   ├── config.py               ← Settings از .env
│   │   ├── security.py             ← هش رمز، JWT، تولید توکن
│   │   ├── permissions.py          ← لیست مجوزها و dependencyها
│   │   ├── exceptions.py           ← استثناهای دامنه
│   │   ├── errors.py               ← handlerهای سراسری خطا
│   │   ├── pagination.py           ← Page/PageParams
│   │   ├── logging.py              ← لاگ JSON با request_id
│   │   ├── persian.py              ← نرمال‌سازی متن فارسی
│   │   └── money.py                ← Decimal، قالب‌بندی تومان
│   ├── db/
│   │   ├── base.py                 ← Base و mixinها (IDMixin، TimestampMixin)
│   │   ├── session.py              ← engine، SessionLocal، get_db
│   │   └── seed.py                 ← داده پایه (نقش، مجوز، انبار پیش‌فرض)
│   ├── modules/
│   │   ├── identity/               ← کاربر، نقش، مجوز، نشست، OTP
│   │   ├── catalog/                ← دسته، برند، نوع، ویژگی، محصول، تنوع
│   │   ├── media/                  ← فایل و تصویر
│   │   ├── pricing/                ← قیمت، تخفیف، تاریخچه قیمت
│   │   ├── inventory/              ← انبار، موجودی، رزرو، گردش
│   │   ├── cart/                   ← سبد
│   │   ├── orders/                 ← سفارش، آیتم، تاریخچه وضعیت
│   │   ├── payments/               ← درگاه، تراکنش، تلاش، بازپرداخت
│   │   ├── shipping/               ← روش و نرخ ارسال، مرسوله
│   │   ├── optical/                ← نسخه چشم، بررسی، گردش طبی
│   │   ├── support/                ← تیکت، چت
│   │   ├── returns/                ← مرجوعی و بازپرداخت
│   │   ├── engagement/             ← علاقه‌مندی و مقایسه
│   │   ├── reviews/                ← نظر و امتیاز (V1)
│   │   ├── content/                ← صفحات، بنر، منو، مقاله، SEO
│   │   ├── notifications/          ← الگو، پیامک، ایمیل، اعلان داخلی
│   │   ├── reports/                ← گزارش‌ها
│   │   └── audit/                  ← Audit Log
│   ├── integrations/               ← آداپترهای بیرونی (قابل تعویض)
│   │   ├── sms/                    ← base.py, console.py, kavenegar.py
│   │   ├── payment/                ← base.py, sandbox.py, zarinpal.py
│   │   └── storage/                ← base.py, local.py, s3.py
│   └── api/
│       └── v1/
│           ├── router.py           ← تجمیع همه روترها
│           ├── deps.py             ← get_current_user، require_permission
│           ├── store/              ← Endpointهای فروشگاه
│           └── admin/              ← Endpointهای پنل مدیریت
├── tests/
│   ├── conftest.py
│   ├── unit/
│   ├── integration/
│   └── api/
└── alembic.ini (ریشه مخزن)
```

### ساختار درون هر ماژول

```
modules/orders/
├── __init__.py
├── models.py        ← ORM (فقط جدول‌های این ماژول)
├── schemas.py       ← Pydantic (input/output)
├── enums.py         ← وضعیت‌های دامنه
├── repository.py    ← کوئری‌های دیتابیس
├── service.py       ← منطق کسب‌وکار
├── exceptions.py    ← خطاهای اختصاصی
└── events.py        ← پیام‌های دامنه (در صورت نیاز)
```

**قاعده مرز ماژول:** ماژول هرگز جدول ماژول دیگر را مستقیم `UPDATE` نمی‌کند. تعامل فقط از طریق `service` عمومی آن ماژول است. مثلاً `orders.service` برای کم کردن موجودی، `inventory.service.reserve()` را صدا می‌زند، نه اینکه روی جدول `inventory_items` بنویسد. این قاعده تنها چیزی است که مهاجرت آینده به سرویس مستقل را ممکن نگه می‌دارد.

## ۳. مسئولیت ماژول‌ها و جهت وابستگی

| ماژول | مسئولیت | وابسته به |
|---|---|---|
| `identity` | کاربر، نقش، مجوز، نشست، OTP، آدرس | media (آواتار) |
| `catalog` | دسته، برند، نوع، ویژگی، محصول، تنوع | media |
| `media` | آپلود، ذخیره، فراداده، اندازه‌های تصویر | — |
| `pricing` | قیمت تنوع، تخفیف، کد تخفیف، تاریخچه | catalog, identity |
| `inventory` | انبار، موجودی، رزرو، گردش | catalog |
| `cart` | سبد موقت و دائمی | catalog, pricing, inventory |
| `orders` | سفارش، Snapshot، تاریخچه وضعیت | cart, inventory, pricing, shipping, optical |
| `payments` | درگاه، تراکنش، Verify، بازپرداخت | orders, notifications |
| `shipping` | روش و نرخ، مرسوله | orders (فقط خواندن آدرس) |
| `optical` | نسخه چشم، بررسی، وضعیت عدسی | orders, media |
| `support` | تیکت، چت | orders, identity |
| `returns` | درخواست، بررسی، بازپرداخت | orders, payments, inventory |
| `engagement` | علاقه‌مندی و مقایسه محصولات | catalog, pricing, inventory |
| `reviews` | نظر، امتیاز، گزارش (V1) | catalog, orders |
| `content` | صفحه، بنر، منو، مقاله، SEO | media |
| `notifications` | الگو، صف، میزبان‌های SMS/ایمیل | identity |
| `reports` | گزارش‌های خواندنی | همه (فقط خواندن) |
| `audit` | ثبت تغییرات حساس | — |

**جهت وابستگی یک‌طرفه** است: `reports` و `audit` به همه وابسته‌اند ولی هیچ‌کس به آن‌ها وابسته نیست. `catalog` هرگز `orders` را import نمی‌کند (جلوگیری از حلقه).

## ۴. قرارداد API

```
GET    /api/v1/store/products
GET    /api/v1/store/products/{slug}
POST   /api/v1/auth/otp/request
POST   /api/v1/admin/products
```

- **نسخه‌بندی** در مسیر (`/v1`).
- تفکیک `store` (عمومی/مشتری) و `admin` (پنل) در مسیر — هر کدام سیاست احراز هویت و مجوز مستقل دارد.
- مستندات خودکار: `/api/docs` (Swagger) و `/api/openapi.json`، فقط در محیط غیرتولیدی یا با احراز هویت مدیر.

### قالب پاسخ خطا (یکسان در کل API)

```json
{
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "message": "موجودی این محصول کافی نیست.",
    "details": [{"field": "quantity", "message": "حداکثر ۳ عدد موجود است."}],
    "request_id": "8f3c..."
  }
}
```

`message` همیشه فارسی و قابل نمایش. `code` پایدار و انگلیسی برای کلاینت. کدهای HTTP: `400` ورودی نامعتبر، `401` احراز هویت نبودن، `403` مجوز نداشتن، `404` نبود منبع، `409` تعارض (SKU تکراری، slug تکراری، موجودی ناکافی، وضعیت نامعتبر)، `422` خطای اعتبارسنجی Pydantic، `429` محدودیت نرخ، `500` خطای داخلی.

### قالب لیست

```json
{"items": [...], "page": 1, "page_size": 20, "total": 143, "total_pages": 8}
```

## ۵. جریان اطلاعات — مثال: ثبت سفارش

```
POST /store/checkout
  1. بررسی احراز هویت و تأیید شماره موبایل        (identity)
  2. خواندن سبد و اعتبارسنجی دوباره موجودی و قیمت   (cart, pricing, inventory)
  3. بررسی نیاز به نسخه برای هر آیتم                (optical)
  4. محاسبه هزینه ارسال بر اساس آدرس و روش          (shipping)
  5. ساخت سفارش + آیتم‌ها با Snapshot در یک تراکنش   (orders)
  6. رزرو موجودی با قفل سطر و بررسی مقدار قابل فروش  (inventory)
  7. ثبت رزروهای سفارش و commit واحد
  8. enqueue اعلان‌ها در outbox خودِ همان تراکنش     (notifications)
  9. ساخت پرداخت با کلید idempotency                 (payments)
```

نکات: هیچ I/O بیرونی (پیامک، درگاه) داخل تراکنش دیتابیس انجام نمی‌شود. مرحله ۶ با `SELECT ... FOR UPDATE` روی سطر موجودی و سپس بررسی `on_hand - reserved >= requested` انجام می‌شود تا دو سفارش هم‌زمان نتوانند موجودی را منفی کنند (FR-ORD-05).

## ۶. مدیریت خطا

| نوع خطا | رفتار |
|---|---|
| خطای دامنه (`InsufficientStockError`) | Mapping به `409` با `code` مشخص |
| خطای اعتبارسنجی (Pydantic) | `422` با `details` فیلدی |
| خطای احراز هویت/مجوز | `401`/`403` بدون افشای علت دقیق |
| خطای پیش‌بینی‌نشده | `500` با `request_id` و ثبت stack در لاگ |

هر Exception دامنه از پایه `AppError(code, message, status_code)` ارث می‌برد. یک exception handler سراسری آن را به قالب بالا تبدیل می‌کند. در تولید هیچ stack trace به کلاینت نمی‌رسد (SEC-14).

## ۷. احراز هویت

- **رمز عبور:** Argon2id (`argon2-cffi`).
- **OTP:** شش رقمی، هش‌شده در دیتابیس، انقضای ۲ دقیقه، حداکثر ۵ تلاش، حداکثر ۳ ارسال در ۱۰ دقیقه برای هر شماره و ۱۰ ارسال در ساعت برای هر IP.
- **نشست:** Access Token کوتاه‌عمر (۱۵ دقیقه، JWT) + Refresh Token بلندعمر (۳۰ روز، رشته تصادفی، هش‌شده در جدول `sessions`). Refresh با هر استفاده چرخش می‌کند؛ استفاده دوباره از Refresh باطل‌شده یک نشانه سرقت است و کل نشست باطل می‌شود.
- **محل نگهداری:** Refresh در کوکی `HttpOnly; Secure; SameSite=Lax`، Access در حافظه کلاینت. این ترکیب از XSS و CSRF هم‌زمان محافظت می‌کند.
- **ابزار:** JWT با `PyJWT`. اضافه شدن `python-jose` یا `fastapi-users` لازم نیست.
- **CSRF:** برای درخواست‌های تغییردهنده‌ای که با کوکی کار می‌کنند، بررسی هدر `Origin` و در غیر این صورت توکن CSRF دوسویه.

## ۸. کنترل دسترسی

```python
require_permission("catalog.product.update")
```

- مجوزها در دیتابیس (`permissions`)، تخصیص به نقش (`role_permissions`)، اتصال کاربر و نقش (`user_roles`).
- Dependency سرور همه مجوزهای Endpoint را بررسی می‌کند (SEC-04). پنهان کردن دکمه در UI فقط تجربه کاربری است، نه امنیت.
- مجوزها سه‌بخشی و صریح: `module.resource.action` (`orders.order.cancel`, `optical.prescription.read`).

## ۹. مدیریت فایل

- آداپتر `StorageBackend` با پیاده‌سازی `LocalStorage` در توسعه و `S3Storage`/دیسک سرور در استقرار.
- فایل‌ها **بیرون از درخت کد** و خارج از مسیر عمومی Web، با URL امضاشده یا streaming کنترل‌شده سرو می‌شوند.
- مسیر ذخیره‌سازی تصادفی است، نه نام کاربر (`media/{uuid}/{hash}.webp`).
- هنگام آپلود: بررسی MIME واقعی با magic bytes، حجم، ابعاد، بازسازی تصویر از طریق Pillow (حذف EXIF و محتوای قابل اجرا)، تولید نسخه‌های `thumb`/`card`/`full` در WebP.
- فایل‌های خصوصی (`is_private=true`) در مخزن جدا و فقط با مجوز و ثبت دسترسی خوانده می‌شوند (SEC-11, SEC-16).

## ۱۰. لاگ، پایش و Audit

- **لاگ ساخت‌یافته JSON:** `request_id`, `user_id`, `method`, `path`, `status`, `duration_ms`, `ip`. هر Request یک `request_id` از هدر یا تولیدشده دارد و در پاسخ برگردانده می‌شود.
- **Audit Log** جدا از لاگ فنی است و در دیتابیس ذخیره می‌شود: چه کسی، چه چیزی، پیش از تغییر و پس از تغییر. برای قیمت، موجودی، وضعیت سفارش، نقش‌ها و مشاهده نسخه.
- **Health Check:** `/health` سبک برای liveness و `/health/ready` که اتصال دیتابیس را آزمایش می‌کند.
- **متریک‌ها:** در MVP فقط شمارنده ظریف؛ Prometheus/OpenTelemetry در نسخه بعد.

## ۱۱. هم‌زمانی و تراکنش

- یک `Session` برای هر Request (`get_db`).
- عملیات حساس (موجودی، پرداخت، شماره سفارش) در تراکنش با `SELECT ... FOR UPDATE`.
- شماره سفارش از `SEQUENCE` پستگرس گرفته می‌شود، نه شمارش سطرها.
- عملیات پرداخت با کلید idempotency و قید یگانه در دیتابیس محافظت می‌شود: دو درخواست هم‌زمان برای یک سفارش، دو تراکنش نمی‌سازند.
- الگوی Outbox: اعلان‌ها در همان تراکنش دامنه در جدول `outbox_messages` ثبت می‌شوند و worker جداگانه ارسال می‌کند. خطای پیامک هرگز تراکنش خرید را برنمی‌گرداند (FR-NOTIF-03).

## ۱۲. استقرار

```
docker-compose.yml
├── db        (postgres:16)
├── api       (uvicorn + FastAPI image)
├── web       (Next.js standalone image)
└── worker    (همان image api با entrypoint worker)
```

- تنظیمات فقط از محیط. `.env` در `.gitignore` و `.env.example` در مخزن.
- مایگریشن در استارت‌آپ از طریق entrypoint با `alembic upgrade head`، با قید اجرای یک‌بار در کانتینر جدا یا `--wait-for`.
- اجرای تولید: `uvicorn` با `--workers` یا `gunicorn -k uvicorn.workers.UvicornWorker`، پشت Nginx با TLS.
- بکاپ: `pg_dump` روزانه + کپی فایل‌های آپلودی؛ اسکریپت `backup.sh` و `restore.sh` مستند می‌شوند (NFR-08).

## ۱۳. تصمیم‌های فنی با دلیل

| تصمیم | انتخاب | چرا | جایگزین رد‌شده |
|---|---|---|---|
| ORM | SQLAlchemy 2.0 sync | سادگی دیباگ و سازگاری با psycopg؛ بار سنگین این پروژه async بهره‌ای نمی‌دهد | async SQLAlchemy: پیچیدگی بیشتر بدون سود واقعی |
| مدل داده ویژگی | EAV کنترل‌شده (attribute/value) + فهرست مقدار گزینشی | فیلتر پویا و مقایسه واقعی می‌خواهد (FR-SEARCH-03) | JSONB تنها: فیلتر تایپ‌دار و ایندکس‌پذیر نیست |
| جست‌وجو | PostgreSQL `tsvector` فارسی + `pg_trgm` | کافی برای MVP، بدون سرویس بیرونی | Elasticsearch: زیرساخت اضافه بی‌دلیل |
| Tailwind | Tailwind + shadcn/ui | RTL و طراحی سازگار سریع، بدون باندل سنگین | MUI: RTL و تم اختصاصی سخت‌تر |
| فرم فرانت | React Hook Form + Zod | اعتبارسنجی هم‌راستا با Pydantic | — |
| تاریخ شمسی | `jdatetime` در بک‌اند، `Intl` با تقویم `persian` در فرانت | بدون کتابخانه سنگین | `moment-jalaali` |
| صف | Outbox + worker سبک | بدون Redis/Celery در MVP طبق CON-05 | Celery |
