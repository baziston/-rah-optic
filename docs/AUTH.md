# احراز هویت، نقش‌ها و دسترسی‌ها

## ۱. جریان ورود

1. `POST /auth/register` یا `POST /auth/login` یک توکن دسترسی برمی‌گرداند.
2. کلاینت توکن را در هدر `Authorization: Bearer <token>` می‌فرستد.
3. سرور در هر درخواست، هش توکن را در جدول `auth_sessions` می‌بیند و اعتبار، انقضا و لغو نشست را بررسی می‌کند.

نکات امنیتی پیاده‌شده:

- گذرواژه با `scrypt` (کتابخانه استاندارد پایتون) هش می‌شود؛ خود گذرواژه هرگز ذخیره نمی‌شود.
- از توکن فقط SHA-256 ذخیره می‌شود؛ افشای دیتابیس به معنی نشست فعال نیست.
- نشست سمت سرور است، بنابراین خروج و غیرفعال‌کردن کاربر فوراً اثر می‌کند.
- ورود ناموفق پیام یکسان می‌گیرد تا وجود حساب لو نرود؛ زمان پاسخ هم با یک هش ساختگی یکسان می‌شود.
- تعداد تلاش ورود محدود است (`LOGIN_MAX_ATTEMPTS` در هر `LOGIN_WINDOW_SECONDS`).
- خطاهای سرور متن عمومی برمی‌گردانند و جزئیات فقط در لاگ می‌ماند.
- تغییر گذرواژه، بقیه نشست‌های کاربر را لغو می‌کند.

## ۲. نقش‌ها و کدهای دسترسی

نقش‌های سیستمی که در مهاجرت ساخته می‌شوند:

| نقش | توضیح |
| --- | --- |
| `admin` | مدیر کل؛ همه دسترسی‌ها |
| `manager` | مدیر فروشگاه؛ محصول، دسته، تنوع، سفارش، مشتری، محتوا، گزارش |
| `support` | پشتیبانی؛ مشاهده محصول و مدیریت سفارش و مشتری |
| `content` | مدیر محتوا؛ مشاهده کاتالوگ و مدیریت محتوا |
| `customer` | مشتری؛ بدون دسترسی به پنل |

کدهای دسترسی: `products:read|write`، `categories:read|write`، `variants:read|write`،
`orders:read|write`، `customers:read|write`، `users:read|write`، `roles:read|write`،
`content:read|write`، `reports:read`، `audit:read`.

نقش دلخواه با هر ترکیبی از این کدها ساخته می‌شود:

```
POST /admin/roles
{"name": "catalog-editor", "title": "ویرایشگر کاتالوگ", "permissions": ["products:read", "products:write"]}
```

فهرست کامل کدها: `GET /admin/permissions`

علاوه بر نقش، پرچم `is_superuser` همه بررسی‌ها را دور می‌زند. فقط یک `is_superuser`
می‌تواند این پرچم را به کسی بدهد.

## ۳. نمونه درخواست‌ها (PowerShell)

```powershell
$base = "http://127.0.0.1:8000"

# ثبت‌نام مشتری
Invoke-RestMethod -Method Post -Uri "$base/auth/register" -ContentType "application/json" -Body (@{
  full_name = "سارا محمدی"; email = "sara@example.com"; password = "CustomerPass123"
} | ConvertTo-Json)

# ورود
$login = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType "application/json" -Body (@{
  identifier = "admin@example.com"; password = "CHANGE_ME"
} | ConvertTo-Json)

$headers = @{ Authorization = "Bearer $($login.access_token)" }

# حساب جاری
Invoke-RestMethod -Uri "$base/auth/me" -Headers $headers

# ساخت نقش
Invoke-RestMethod -Method Post -Uri "$base/admin/roles" -Headers $headers -ContentType "application/json" -Body (@{
  name = "catalog-editor"; title = "ویرایشگر کاتالوگ"; permissions = @("products:read","products:write")
} | ConvertTo-Json)
```

خروجی مورد انتظار ورود موفق:

```
access_token : <رشته توکن>
token_type   : bearer
expires_at   : 2026-12-28T...
user         : @{ id=...; full_name=...; role=@{ name=admin; ... } }
```

## ۴. خطاهای متعارف

| کد | معنا |
| --- | --- |
| 401 | توکن ندارد، منقضی شده یا لغو شده است |
| 403 | وارد شده است اما دسترسی لازم را ندارد |
| 409 | تعارض داده (ایمیل، slug یا SKU تکراری) |
| 422 | ورودی نامعتبر (اعتبارسنجی Pydantic) |
| 429 | تعداد تلاش ورود بیش از حد مجاز |

## ۵. کارهای باقی‌مانده در این حوزه

1. بازیابی گذرواژه فراموش‌شده (نیازمند سرویس ایمیل یا پیامک).
2. تأیید ایمیل یا شماره موبایل.
3. ورود دومرحله‌ای.
4. انتقال محدودیت نرخ به Redis هنگام اجرا با چند پردازه.
5. صفحه مدیریت کاربران و نقش‌ها در پنل (اکنون فقط API موجود است).
