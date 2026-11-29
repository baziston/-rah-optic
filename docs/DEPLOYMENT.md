# استقرار، پیکربندی و پشتیبان‌گیری

این سند وضعیت فعلی را پوشش می‌دهد. Docker، Nginx و HTTPS هنوز در مخزن فایلی ندارند و
در مرحله استقرار اضافه می‌شوند.

## ۱. تنظیمات محیطی

همه تنظیمات از متغیر محیطی خوانده می‌شوند؛ `.env` فقط برای توسعه است. در تولید متغیرها را
از سیستم استقرار (systemd، Docker، پنل سرور) بدهید و فایل `.env` را روی سرور نگه ندارید.

| متغیر | توضیح |
| --- | --- |
| `DATABASE_URL` | رشته اتصال `postgresql+psycopg://...` |
| `ENVIRONMENT` | `development` یا `production` |
| `DEBUG` | در تولید `false` |
| `ACCESS_TOKEN_TTL_HOURS` | مدت اعتبار توکن دسترسی |
| `PASSWORD_MIN_LENGTH` | حداقل طول گذرواژه |
| `LOGIN_MAX_ATTEMPTS` / `LOGIN_WINDOW_SECONDS` | محدودیت تلاش ورود |
| `BACKEND_CORS_ORIGINS` | آرایه JSON از مبدأهای مجاز |

فهرست کامل در `.env.example`.

## ۲. مهاجرت پایگاه داده

```powershell
alembic upgrade head      # رساندن به آخرین نسخه
alembic current           # نسخه فعلی
alembic history           # فهرست مهاجرت‌ها
alembic downgrade -1      # بازگشت یک مرحله
```

همه مهاجرت‌ها `downgrade` دارند، بنابراین بازگشت ممکن است. پیش از هر `downgrade` روی
پایگاه داده تولید، پشتیبان بگیرید.

## ۳. اجرای سرور در تولید

```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips "127.0.0.1"
```

- `--proxy-headers` فقط وقتی که یک reverse proxy (Nginx/IIS) جلوی برنامه است و
  `--forwarded-allow-ips` محدود به همان proxy باشد؛ در غیر این صورت IP واقعی قابل جعل است.
- محدودیت نرخ ورود در حافظه هر پردازه است. با بیش از یک پردازه، شمارنده‌ها بین پردازه‌ها
  مشترک نیست؛ برای تولید چندپردازه‌ای باید به Redis منتقل شود.
- `--reload` فقط برای توسعه است.

## ۴. پشتیبان‌گیری

پشتیبان منطقی روزانه:

```powershell
$env:PGPASSWORD = "PASSWORD"
pg_dump -U rah_optic -h localhost -Fc -f "C:\backup\rah_optic_$(Get-Date -Format yyyyMMdd_HHmm).dump" rah_optic
```

- فایل `.dump` را خارج از سرور برنامه نگه دارید (فضای جدا یا سرویس پشتیبان‌گیری).
- دست‌کم یک نسخه روزانه و یک نسخه ماهانه نگه دارید.
- فایل‌های آپلودی (پس از پیاده‌سازی مدیریت رسانه) باید جداگانه پشتیبان گرفته شوند؛
  پشتیبان دیتابیس شامل آن‌ها نیست.

## ۵. بازیابی

```powershell
# روی پایگاه داده خالی
$env:PGPASSWORD = "PASSWORD"
pg_restore -U rah_optic -h localhost -d rah_optic_restore --no-owner "C:\backup\rah_optic_20261128_1200.dump"
```

سپس `alembic current` را بررسی کنید تا نسخه مهاجرت با کد اجرا‌شده هم‌خوان باشد.

## ۶. لاگ و مانیتورینگ پایه

- برنامه لاگ‌ها را با `logging` تولید می‌کند و خطاهای پیش‌بینی‌نشده با traceback ثبت می‌شوند
  (در پاسخ HTTP متن عمومی برمی‌گردد).
- `/health` برای بررسی سلامت سرویس مناسب است.
- در تولید، خروجی Uvicorn را به فایل یا سرویس جمع‌آوری لاگ بدهید.

## ۷. کارهای باقی‌مانده در این مرحله

1. `Dockerfile` و `docker-compose.yml` برای برنامه و PostgreSQL.
2. تنظیم Nginx و گواهی HTTPS.
3. سرویس systemd یا معادل آن برای اجرای خودکار.
4. پشتیبان‌گیری خودکار زمان‌بندی‌شده و آزمون بازیابی دوره‌ای.
5. Config انتقال محدودیت نرخ به Redis.
