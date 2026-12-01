# قرارداد API — Rah Optic v1

نسخه ۱.۰ — پیش‌نویس. قرارداد پیش از توسعه فرانت‌اند نهایی می‌شود (مرحله ۴ نقشه راه).

---

## ۱. قواعد عمومی

| مورد | قاعده |
|---|---|
| پیشوند | `/api/v1` |
| تفکیک | `/store/...` برای مشتری، `/admin/...` برای پنل |
| احراز هویت | `Authorization: Bearer <access_token>`؛ Refresh در کوکی `HttpOnly` |
| صفحه‌بندی | `?page=1&page_size=20` (حداکثر ۱۰۰) |
| مرتب‌سازی | `?sort=-created_at` (منفی = نزولی) |
| فیلتر | با نام فیلد: `?status=paid&category_id=...` |
| تاریخ | ورودی/خروجی ISO 8601 UTC (`2026-11-29T10:30:00Z`)؛ نمایش شمسی در کلاینت |
| پول | عدد صحیح تومان. `1250000` نه `"1,250,000 تومان"` |
| زبان خطا | `message` فارسی، `code` انگلیسی پایدار |
| Idempotency | هدر `Idempotency-Key` در `POST /payments` و `POST /checkout` |

### کدهای خطای دامنه

`VALIDATION_ERROR`, `UNAUTHORIZED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`,
`SLUG_TAKEN`, `SKU_TAKEN`, `INSUFFICIENT_STOCK`, `INVALID_ORDER_STATUS_TRANSITION`,
`PRESCRIPTION_REQUIRED`, `PRESCRIPTION_NOT_APPROVED`, `PAYMENT_ALREADY_VERIFIED`,
`PAYMENT_STATUS_UNKNOWN`, `OTP_RATE_LIMITED`, `OTP_INVALID`, `OTP_EXPIRED`,
`ACCOUNT_LOCKED`, `PHONE_NOT_VERIFIED`, `DISCOUNT_INVALID`, `DISCOUNT_EXHAUSTED`,
`RETURN_WINDOW_EXPIRED`, `FILE_TOO_LARGE`, `FILE_TYPE_NOT_ALLOWED`,
`COMPARISON_LIMIT_EXCEEDED`, `COMPARISON_TYPE_MISMATCH`.

---

## ۲. احراز هویت

| Method | URL | ورودی | خروجی | مجوز | خطاها |
|---|---|---|---|---|---|
| POST | `/auth/register` | `phone`, `password?`, `first_name?` | `{user, access_token}` | عمومی | 409 شماره تکراری، 422 |
| POST | `/auth/otp/request` | `phone`, `purpose` | `{expires_in, resend_after}` | عمومی | 429 `OTP_RATE_LIMITED` |
| POST | `/auth/otp/verify` | `phone`, `code`, `purpose` | `{user, access_token, is_new_user}` | عمومی | 400 `OTP_INVALID`/`OTP_EXPIRED`، 429 |
| POST | `/auth/login` | `phone`, `password` | `{user, access_token}` + کوکی refresh | عمومی | 401، 423 `ACCOUNT_LOCKED` |
| POST | `/auth/refresh` | کوکی | `{access_token}` | کوکی معتبر | 401 |
| POST | `/auth/logout` | — | 204 | کاربر | 401 |
| POST | `/auth/password/reset` | `phone`, `code`, `new_password` | 204 | عمومی | 400، 429 |
| POST | `/auth/password/change` | `current_password`, `new_password` | 204 | کاربر | 400 |
| GET | `/auth/sessions` | — | `[{id, user_agent, ip, last_used_at, is_current}]` | کاربر | 401 |
| DELETE | `/auth/sessions/{id}` | — | 204 | کاربر (نشست خودش) | 404 |

`access_token` عمر ۱۵ دقیقه. `refresh` در کوکی `HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth`.

---

## ۳. پروفایل و آدرس

| Method | URL | مجوز |
|---|---|---|
| GET / PATCH | `/store/me` | کاربر |
| GET / POST | `/store/me/addresses` | کاربر |
| PATCH / DELETE | `/store/me/addresses/{id}` | کاربر (مالک) |
| POST | `/store/me/addresses/{id}/default` | کاربر |

اعتبارسنجی آدرس: `phone` با الگوی `^09\d{9}$`، `postal_code` با `^\d{10}$`، `province` در فهرست استان‌های مجاز.

---

## ۴. کاتالوگ عمومی (فروشگاه)

| Method | URL | توضیح | خروجی |
|---|---|---|---|
| GET | `/store/categories` | درخت دسته‌بندی فعال | `[{id, name, slug, children}]` |
| GET | `/store/categories/{slug}` | جزئیات + مسیر والدها | دسته با `breadcrumb` |
| GET | `/store/brands` | برندهای فعال | لیست |
| GET | `/store/products` | لیست با فیلتر | صفحه‌بندی‌شده |
| GET | `/store/products/{slug}` | جزئیات با تنوع، ویژگی، تصاویر، نظرات تأییدشده | محصول |
| GET | `/store/products/{slug}/related` | پیشنهاد مرتبط | لیست ۸ آیتمی |
| GET | `/store/product-types/{slug}/filters` | فیلترهای پویا برای این نوع محصول | `[{attribute, data_type, options, min, max}]` |
| GET | `/store/search?q=` | جست‌وجو با نرمال‌سازی فارسی | صفحه‌بندی‌شده |

پارامترهای `GET /store/products`: `category_slug`, `brand_slug`, `type_slug`, `min_price`, `max_price`, `in_stock`, `on_sale`, `sort`, `page`, `page_size`, و `attr[frame_material]=metal` برای ویژگی‌های پویا.

**سیاست کش:** لیست‌ها `Cache-Control: public, max-age=60`؛ جزئیات محصول `s-maxage=300, stale-while-revalidate=600`. هر تغییر کاتالوگ با `cache-tag` مربوطه در لایه CDN پاک می‌شود.

---

## ۵. پنل مدیریت — کاتالوگ

همه Endpointها به مجوز `catalog.*` نیاز دارند. خروجی خطای 403 با `FORBIDDEN`.

### دسته‌بندی
| Method | URL | مجوز | خطاها |
|---|---|---|---|
| GET | `/admin/categories` | `catalog.category.read` | — |
| POST | `/admin/categories` | `catalog.category.create` | 409 `SLUG_TAKEN` |
| PATCH | `/admin/categories/{id}` | `catalog.category.update` | 409، 400 حلقه والد |
| DELETE | `/admin/categories/{id}` | `catalog.category.delete` | 409 دارد فرزند یا محصول |

### برند / نوع محصول / ویژگی
| Method | URL | یادداشت |
|---|---|---|
| CRUD | `/admin/brands` | حذف برند دارای محصول → 409 |
| CRUD | `/admin/product-types` | حذف نوع دارای محصول → 409 |
| CRUD | `/admin/attributes` | `code` immutable پس از ایجاد |
| CRUD | `/admin/attributes/{id}/options` | `value` یکتا در هر ویژگی |

### محصول
| Method | URL | توضیح |
|---|---|---|
| GET | `/admin/products` | فیلتر: `status`, `category_id`, `brand_id`, `type_id`, `q`, `low_stock` |
| POST | `/admin/products` | ایجاد با ویژگی‌ها و تنوع‌ها در یک درخواست اتمی |
| GET | `/admin/products/{id}` | کامل شامل قیمت، موجودی، رسانه |
| PATCH | `/admin/products/{id}` | به‌روزرسانی جزئی |
| POST | `/admin/products/{id}/publish` | تغییر به `active` با اعتبارسنجی کامل |
| POST | `/admin/products/{id}/archive` | آرشیو، بدون حذف |
| DELETE | `/admin/products/{id}` | فقط اگر در هیچ سفارشی نیست؛ وگرنه 409 |
| PUT | `/admin/products/{id}/attributes` | جایگزینی کامل مقادیر ویژگی |
| PUT | `/admin/products/{id}/variants` | جایگزینی مجموعه تنوع‌ها با اعتبارسنجی یکتایی |
| PUT | `/admin/products/{id}/variants/{variant_id}/options` | تنظیم ترکیب ویژگی |

نمونه بدنه `POST /admin/products`:

```json
{
  "name": "فریم نمونه",
  "slug": "frame-sample",
  "sku": "FR-001",
  "product_type_id": "uuid",
  "category_id": "uuid",
  "brand_id": "uuid",
  "requires_prescription": true,
  "short_description": "...",
  "description": "...",
  "attributes": {"frame_material": "metal", "frame_shape": "round"},
  "variants": [
    {"sku": "FR-001-BLK", "name": "مشکی", "options": {"color": "black", "size": "52"}, "price": 4500000, "quantity": 10}
  ],
  "media": [{"media_id": "uuid", "is_primary": true, "position": 0}]
}
```

اعتبارسنجی مهم: `attribute` باید متعلق به `product_type` باشد؛ `option` باید در `attribute_options` وجود داشته باشد؛ ویژگی `is_variant_option=false` نمی‌تواند در `options` تنوع بیاید.

---

## ۶. قیمت، تخفیف و موجودی

| Method | URL | مجوز | توضیح |
|---|---|---|---|
| PUT | `/admin/variants/{id}/price` | `pricing.price.update` | ثبت قیمت جدید + تاریخچه |
| GET | `/admin/variants/{id}/price-history` | `pricing.price.read` | تاریخچه |
| CRUD | `/admin/discounts` | `pricing.discount.manage` | اعتبارسنجی بازه و سقف |
| POST | `/admin/discounts/validate` | `pricing.discount.manage` | پیش‌نمایش اعمال روی سبد |
| GET | `/admin/inventory` | `inventory.read` | با `low_stock=true` |
| POST | `/admin/inventory/{item_id}/adjust` | `inventory.adjust` | بدنه: `{"delta": 5, "reason": "خرید از تأمین‌کننده"}` — `reason` اجباری |
| GET | `/admin/inventory/{item_id}/movements` | `inventory.read` | دفتر گردش |

`POST /admin/inventory/{item_id}/adjust` هرگز مقدار مطلق نمی‌پذیرد، فقط `delta` با `reason`؛ نتیجه همیشه در `inventory_movements` ثبت می‌شود (FR-INV-07).

---

## ۶.۱ علاقه‌مندی و مقایسه (فروشگاه)

| Method | URL | مجوز | توضیح |
|---|---|---|---|
| GET | `/store/wishlist` | کاربر | لیست با قیمت و موجودی تازه |
| POST | `/store/wishlist` | کاربر | `{product_id}` — تکراری بودن خطا نیست، همان سطر برمی‌گردد (idempotent) |
| DELETE | `/store/wishlist/{product_id}` | کاربر | — |
| GET | `/store/comparison` | عمومی | با توکن مقایسه سبد یا سشن |
| POST | `/store/comparison/items` | عمومی | `{product_id}` |
| DELETE | `/store/comparison/items/{product_id}` | عمومی | — |
| GET | `/store/comparison/table?ids=a,b,c` | عمومی | جدول ویژگی‌ها |

اعتبارسنجی مقایسه: حداکثر ۴ محصول، همه از یک `product_type_id`. خطای `COMPARISON_TYPE_MISMATCH` با پیام «برای مقایسه، محصولات باید از یک نوع باشند.» و `COMPARISON_LIMIT_EXCEEDED` با پیام «حداکثر ۴ محصول را می‌توانید مقایسه کنید.»

پاسخ `/store/comparison/table` ساختار ویژگی‌محور دارد، نه محصول‌محور، تا تعداد متفاوت ویژگی هر محصول به‌درستی نمایش داده شود:

```json
{
  "attributes": [
    {"name": "جنس فریم", "is_comparable": true,
     "values": {"prod-uuid-1": "فلز", "prod-uuid-2": "استات", "prod-uuid-3": "تیتانیوم"}}
  ],
  "highlight_differences": true
}
```

---

## ۷. سبد و سفارش (فروشگاه)

| Method | URL | توضیح | خطاها |
|---|---|---|---|
| GET | `/store/cart` | سبد فعلی با قیمت تازه | — |
| POST | `/store/cart/items` | `{variant_id, quantity}` | 409 `INSUFFICIENT_STOCK` |
| PATCH | `/store/cart/items/{id}` | `{quantity}` | 409 |
| DELETE | `/store/cart/items/{id}` | — | 404 |
| POST | `/store/cart/discount` | `{code}` | 400 `DISCOUNT_INVALID` |
| POST | `/store/checkout/quote` | پیش‌فاکتور: هزینه ارسال، کد تخفیف، هم‌چنین بررسی موجودی | 409 |
| POST | `/store/checkout` | ایجاد سفارش. `executive` body: `{address_id, shipping_method_id, prescription_id?, note?, discount_code?, payment_gateway?}` | 401، **422 `PHONE_NOT_VERIFIED`**، **422 `PRESCRIPTION_REQUIRED`**، 409 `INSUFFICIENT_STOCK`، 429 |
| GET | `/store/orders` | سفارش‌های من | — |
| GET | `/store/orders/{number}` | جزئیات + تاریخچه وضعیت + پرداخت‌ها + مرسوله | 404 |
| POST | `/store/orders/{number}/cancel` | لغو مشروط به وضعیت و قاعده | 409 `INVALID_ORDER_STATUS_TRANSITION` |

`POST /store/checkout` با هدر `Idempotency-Key`؛ همان کلید، همان سفارش را برمی‌گرداند و سفارش دومی نمی‌سازد.

پاسخ `checkout`:

```json
{
  "order": {"order_number": "RO-1405-000123", "status": "awaiting_payment", "total_amount": 6750000},
  "payment": {"redirect_url": "https://gateway.example/pay/...", "gateway": "zarinpal"}
}
```

**هیچ مبلغی از کلاینت پذیرفته نمی‌شود.** `total_amount` توسط سرور حساب می‌شود و کلاینت آن را فقط نمایش می‌دهد.

---

## ۸. پرداخت

| Method | URL | توضیح | خطاها |
|---|---|---|---|
| GET | `/store/payments/{order_number}` | وضعیت پرداخت سفارش | 404 |
| POST | `/store/payments/{order_number}/retry` | تلاش مجدد با درگاه جایگزین | 409 `PAYMENT_ALREADY_VERIFIED`, 503 `PAYMENT_STATUS_UNKNOWN` |
| POST | `/store/payments/{order_number}/verify` | ورودی: `{authority, status}` | 400 پرداخت ناموفق، 409 پرداخت قبلاً تأیید شده |
| GET | `/payments/callback/{gateway}` | بازگشت از درگاه (بدون احراز هویت، با اعتبارسنجی امضا/authority) | redirect به صفحه نتیجه |

قاعده: `verify` فقط سمت سرور و با فراخوانی API درگاه انجام می‌شود (BR-06). هر تلاش در `payment_attempts` ثبت می‌شود.

---

## ۹. نسخه چشم

| Method | URL | مجوز | توضیح |
|---|---|---|---|
| POST | `/store/prescriptions` | کاربر | `od_*`, `os_*`, `patient_name`, `consent=true` |
| GET | `/store/prescriptions` | کاربر | فقط نسخه‌های خودش |
| GET | `/store/prescriptions/{id}` | کاربر (مالک) | |
| POST | `/store/prescriptions/{id}/scan` | کاربر (مالک) | آپلود تصویر، `is_private=true` |
| DELETE | `/store/prescriptions/{id}` | کاربر (مالک) | حذف پیش از تأیید سفارش |
| GET | `/admin/prescriptions` | `optical.prescription.read` | صف بررسی |
| POST | `/admin/prescriptions/{id}/review` | `optical.prescription.review` | `{decision, note}` |

اعتبارسنجی مقدار: `sph` بین −۳۰ و +۳۰، `cyl` بین −۱۰ و ۰، `axis` بین ۰ و ۱۸۰، `pd` بین ۴۰ و ۸۰. پیام فارسی: «محور (AXIS) باید عددی بین ۰ تا ۱۸۰ باشد.»

**هر بار مشاهده نسخه توسط ادمین در `audit_logs` ثبت می‌شود** با `action: prescription.view` (SEC-16).

---

## ۱۰. پشتیبانی و مرجوعی

| Method | URL | مجوز |
|---|---|---|
| GET / POST | `/store/tickets` | کاربر |
| GET | `/store/tickets/{number}` | کاربر (مالک) |
| POST | `/store/tickets/{number}/messages` | کاربر (مالک) |
| POST | `/store/tickets/{number}/rate` | کاربر (مالک، پس از بسته شدن) |
| GET | `/store/chat` | کاربر |
| POST | `/store/chat/messages` | کاربر |
| POST | `/store/chat/convert-to-ticket` | کاربر |
| GET | `/admin/tickets` | `support.ticket.read` |
| PATCH | `/admin/tickets/{id}` | `support.ticket.manage` — تغییر وضعیت، تخصیص |
| POST | `/admin/tickets/{id}/messages` | `support.ticket.reply` (با `is_internal`) |
| GET / POST | `/store/returns` | کاربر |
| GET | `/admin/returns` | `returns.read` |
| POST | `/admin/returns/{id}/review` | `returns.review` — `{decision, refund_amount?, note}` |

---

## ۱۱. محتوا و تنظیمات

| Method | URL | مجوز |
|---|---|---|
| GET | `/store/pages/{slug}` | عمومی |
| GET | `/store/banners?position=home_hero` | عمومی |
| GET | `/store/menus/{code}` | عمومی |
| GET | `/store/articles` / `/store/articles/{slug}` | عمومی |
| GET | `/sitemap.xml` / `/robots.txt` | عمومی (خارج از `/api`) |
| CRUD | `/admin/pages`, `/admin/banners`, `/admin/articles`, `/admin/menus` | `content.*` |
| GET / PATCH | `/admin/settings` | `system.settings.read` / `.update` |
| GET | `/admin/shipping-methods` + `/rates` | `shipping.manage` |
| GET | `/admin/payment-gateways` | `payments.gateway.manage` |

محتوای HTML صفحات در بک‌اند با whitelist پاک‌سازی می‌شود (جلوگیری از XSS ذخیره‌شده).

---

## ۱۲. رسانه

| Method | URL | مجوز | توضیح |
|---|---|---|---|
| POST | `/admin/media` | `media.upload` | `multipart/form-data`، حداکثر ۵MB، `image/jpeg|png|webp` |
| DELETE | `/admin/media/{id}` | `media.delete` | فقط اگر به محصول متصل نیست |

پاسخ شامل `{id, url, variants: {thumb, card, full}, width, height, mime_type}`. بررسی نوع واقعی با magic bytes، نه `Content-Type` هدر (SEC-10).

---

## ۱۳. گزارش و داشبورد

| Method | URL | مجوز |
|---|---|---|
| GET | `/admin/dashboard` | `reports.dashboard.read` |
| GET | `/admin/reports/sales?from=&to=&group_by=day\|month\|product\|category` | `reports.sales.read` |
| GET | `/admin/reports/orders?status=&from=&to=` | `reports.orders.read` |
| GET | `/admin/reports/inventory?low_stock=true` | `reports.inventory.read` |
| GET | `/admin/reports/returns` | `reports.returns.read` |
| GET | `/admin/reports/support` | `reports.support.read` |

پاسخ `dashboard`:

```json
{
  "orders_today": 12,
  "orders_today_change_percent": 8.3,
  "sales_today": 42500000,
  "sales_month": 1240000000,
  "pending_orders": 7,
  "failed_payments_24h": 2,
  "low_stock_count": 5,
  "open_tickets": 3,
  "pending_returns": 1,
  "new_customers_7d": 21
}
```

همه گزارش‌ها فقط از سفارش‌های `paid` به بعد محاسبه می‌شوند. سفارش لغوشده یا پرداخت‌نشده در فروش نمی‌آید. این قاعده در همان کوئری گزارش اعمال می‌شود، نه در فرانت‌اند.

---

## ۱۴. مجوزهای پایه (seed)

```
catalog.category.read|create|update|delete
catalog.brand.*, catalog.producttype.*, catalog.attribute.*
catalog.product.read|create|update|delete|publish
pricing.price.read|update, pricing.discount.manage
inventory.read|adjust
orders.order.read|update|cancel
optical.prescription.read|review
support.ticket.read|reply|manage, support.chat.manage
returns.read|review
content.page.*, content.banner.*, content.article.*, content.menu.*
media.upload|delete
reports.dashboard.read, reports.sales.read, reports.orders.read,
reports.inventory.read, reports.returns.read, reports.support.read
payments.gateway.manage, shipping.manage
system.user.read|manage, system.role.manage, system.settings.read|update, system.audit.read
```
