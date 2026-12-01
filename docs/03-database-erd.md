# طراحی پایگاه داده و ERD — Rah Optic

نسخه ۱.۰ — پیش‌نویس برای تأیید

---

## ۱. اصول طراحی

| اصل | کاربرد در این پروژه |
|---|---|
| شناسه | `UUID v4` برای همه کلیدهای اصلی؛ تولید در برنامه (`uuid.uuid4`). هیچ شناسه عددی در API نمایش داده نمی‌شود. |
| پول | `NUMERIC(14,0)` به **تومان** (عدد صحیح). هرگز `Float`. مبلغ کل در سطح سفارش نیز `NUMERIC(14,0)`. |
| زمان | `TIMESTAMPTZ` و ذخیره UTC. نمایش با تقویم شمسی در لایه UI. |
| نرمال‌سازی | 3NF برای داده عملیاتی؛ داده تاریخی (Snapshot سفارش) عمداً غیرنرمال و در `JSONB` تا تغییر کاتالوگ، سفارش قدیمی را تغییر ندهد. |
| حذف | حذف فیزیکی محصول ممنوع؛ `is_active`/`archived_at`. حذف فیزیکی فقط برای داده گذرا (OTP منقضی، سبد رهاشده). |
| حسابرسی | `created_at` / `updated_at` در همه جداول از طریق mixin؛ تغییرات حساس در `audit_logs`. |
| یکتایی | با ایندکس یکتا در دیتابیس تضمین می‌شود، نه فقط در کد. |
| حالات | `ENUM` بومی پستگرس برای وضعیت‌های پایدار، `VARCHAR + CHECK` برای لیست‌های در حال رشد. |

### دو تغییر بنیادی نسبت به schema فعلی

**۱) موجودی از محصول خارج می‌شود.**
ستون‌های `products.stock_quantity` و `product_variants.stock_quantity` **منبع حقیقت نیستند**. منبع حقیقت `inventory_items` (و گردش آن در `inventory_movements`) است.

**۲) برند، نوع محصول، ویژگی و رسانه موجودیت مستقل می‌شوند.**
`products.brand` (رشته آزاد) حذف و به `brand_id` تبدیل می‌شود. `product_variants.attributes` (JSON) به ساختار EAV منتقل می‌شود.

هر دو تغییر با **مهاجرت افزایشی** انجام می‌شوند، نه بازنویسی مایگریشن‌های موجود (بخش ۹).

---

## ۲. ERD — نمای کلان

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : grants
    roles ||--o{ role_permissions : has
    permissions ||--o{ role_permissions : in
    users ||--o{ sessions : opens
    users ||--o{ addresses : owns
    users ||--o{ orders : places

    brands ||--o{ products : brands
    product_types ||--o{ products : types
    categories ||--o{ products : contains
    categories ||--o{ categories : parent_of
    products ||--o{ product_variants : has
    products ||--o{ product_attribute_values : has
    attributes ||--o{ product_attribute_values : defines
    attributes ||--o{ attribute_options : offers
    product_variants ||--o{ variant_option_values : has
    attribute_options ||--o{ variant_option_values : chosen
    product_variants ||--o{ prices : priced_by
    product_variants ||--o{ inventory_items : stocked_as

    warehouses ||--o{ inventory_items : holds
    inventory_items ||--o{ inventory_movements : logs
    product_variants ||--o{ stock_reservations : reserves

    users ||--o{ carts : owns
    carts ||--o{ cart_items : contains
    product_variants ||--o{ cart_items : added

    orders ||--o{ order_items : contains
    orders ||--o{ order_status_history : tracks
    orders ||--o{ payments : paid_by
    orders ||--o{ shipments : ships
    orders ||--o{ return_requests : subject_of
    payments ||--o{ payment_attempts : attempts
    product_variants ||--o{ order_items : snapshot_of

    users ||--o{ eye_prescriptions : submits
    eye_prescriptions ||--o{ prescription_reviews : reviewed
    orders ||--o{ eye_prescriptions : uses

    users ||--o{ tickets : opens
    tickets ||--o{ ticket_messages : has
    users ||--o{ chat_sessions : opens
    chat_sessions ||--o{ chat_messages : has
```

---

## ۳. دیکشنری جداول — ماژول identity

### `users`
| ستون | نوع | قید |
|---|---|---|
| `id` | UUID | PK |
| `phone` | VARCHAR(11) | NOT NULL, UNIQUE — نرمال‌شده به `09xxxxxxxxx` |
| `phone_verified_at` | TIMESTAMPTZ | NULL |
| `email` | VARCHAR(254) | NULL, UNIQUE (case-insensitive) |
| `password_hash` | VARCHAR(255) | NULL (کاربر فقط OTP منطقی است) |
| `first_name`, `last_name` | VARCHAR(100) | NULL |
| `is_active` | BOOLEAN | NOT NULL DEFAULT true |
| `is_staff` | BOOLEAN | NOT NULL DEFAULT false |
| `failed_login_count` | SMALLINT | NOT NULL DEFAULT 0 |
| `locked_until` | TIMESTAMPTZ | NULL |
| `last_login_at` | TIMESTAMPTZ | NULL |
| `marketing_opt_in` | BOOLEAN | NOT NULL DEFAULT false (FR-NOTIF-04) |
| `created_at`, `updated_at` | TIMESTAMPTZ | NOT NULL |

ایندکس: `phone` (unique), `email` (unique partial where not null), `created_at DESC`.

قواعد حذف: کاربر دارای سفارش حذف نمی‌شود؛ `is_active=false`.

### `roles` / `permissions` / `role_permissions` / `user_roles`
| جدول | ستون‌های کلیدی |
|---|---|
| `roles` | `id`, `code` VARCHAR(50) UNIQUE, `name` VARCHAR(100), `is_system` BOOL |
| `permissions` | `id`, `code` VARCHAR(100) UNIQUE (`catalog.product.update`), `module` VARCHAR(50) |
| `role_permissions` | `role_id` FK→roles (CASCADE), `permission_id` FK→permissions (CASCADE), PK مرکب |
| `user_roles` | `user_id` FK→users (CASCADE), `role_id` FK→roles (RESTRICT), PK مرکب |

### `sessions`
| ستون | نوع | قید |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | FK→users ON DELETE CASCADE, NOT NULL |
| `refresh_token_hash` | CHAR(64) | UNIQUE NOT NULL (SHA-256) |
| `user_agent` | VARCHAR(300) | NULL |
| `ip_address` | INET | NULL |
| `expires_at` | TIMESTAMPTZ | NOT NULL |
| `revoked_at` | TIMESTAMPTZ | NULL |
| `created_at`, `last_used_at` | TIMESTAMPTZ | NOT NULL |

ایندکس: `(user_id, revoked_at)`, `expires_at`.

### `otp_codes`
| ستون | نوع | قید |
|---|---|---|
| `id` | UUID | PK |
| `phone` | VARCHAR(11) | NOT NULL, indexed |
| `purpose` | VARCHAR(20) | NOT NULL CHECK IN (`login`,`register`,`verify_phone`,`reset_password`) |
| `code_hash` | CHAR(64) | NOT NULL |
| `attempts` | SMALLINT | NOT NULL DEFAULT 0 |
| `expires_at` | TIMESTAMPTZ | NOT NULL |
| `consumed_at` | TIMESTAMPTZ | NULL |
| `ip_address` | INET | NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |

ایندکس: `(phone, purpose, created_at DESC)` برای شمارش نرخ ارسال.

### `addresses`
`id`, `user_id` FK (CASCADE), `title` VARCHAR(50), `recipient_name` VARCHAR(150), `recipient_phone` VARCHAR(11), `province` VARCHAR(50), `city` VARCHAR(80), `postal_code` VARCHAR(10), `address_line` TEXT, `is_default` BOOL, timestamps.
ایندکس: `(user_id)`, ایندکس یکتای جزئی روی `(user_id) WHERE is_default`.

---

## ۴. دیکشنری جداول — ماژول catalog

### `categories` (موجود — گسترش)
ستون‌های جدید: `meta_title` VARCHAR(250), `meta_description` VARCHAR(500), `depth` SMALLINT (denormalized برای پرس‌وجوی درخت), `path` TEXT (مثل `/frames/man/`).

قید جلوگیری از حلقه: در سرویس با پیمایش جد والدها بررسی می‌شود (A7) و یک `CheckConstraint("parent_id <> id")` در دیتابیس به‌عنوان خط دفاع دوم.

### `brands` (جدید)
| ستون | نوع |
|---|---|
| `id` | UUID PK |
| `name` | VARCHAR(120) NOT NULL |
| `slug` | VARCHAR(140) UNIQUE NOT NULL |
| `logo_media_id` | UUID FK→media_assets ON DELETE SET NULL |
| `description` | TEXT NULL |
| `is_active` | BOOL NOT NULL DEFAULT true |
| `sort_order` | INT NOT NULL DEFAULT 0 |
| timestamps | |

### `product_types` (جدید)
`id`, `name` VARCHAR(100) NOT NULL (`عینک طبی`, `عینک آفتابی`, `عدسی`, `لوازم جانبی`), `slug` UNIQUE, `is_active`, `sort_order`.
وجود این جدول همان چیزی است که FR-CAT-04 و امکان «تعریف نوع محصول جدید بدون تغییر کد» را ممکن می‌کند.

### `attributes` (جدید)
| ستون | نوع | قید |
|---|---|---|
| `id` | UUID | PK |
| `product_type_id` | UUID | FK→product_types ON DELETE CASCADE, NULL برای ویژگی عمومی |
| `code` | VARCHAR(60) | NOT NULL (`frame_material`, `lens_index`) |
| `name` | VARCHAR(120) | NOT NULL |
| `data_type` | VARCHAR(20) | NOT NULL CHECK IN (`text`,`number`,`boolean`,`select`,`multiselect`,`measurement`) |
| `unit` | VARCHAR(20) | NULL (`mm`, `گرم`, `دیوپتر`) |
| `is_filterable` | BOOL | NOT NULL DEFAULT false |
| `is_comparable` | BOOL | NOT NULL DEFAULT false |
| `is_variant_option` | BOOL | NOT NULL DEFAULT false — این ویژگی، تنوع می‌سازد (رنگ، سایز) |
| `sort_order` | INT | NOT NULL DEFAULT 0 |

قید: `UNIQUE (product_type_id, code)`.

### `attribute_options` (جدید)
`id`, `attribute_id` FK (CASCADE), `value` VARCHAR(100), `label` VARCHAR(120), `sort_order` INT, `hex_color` VARCHAR(7) NULL, `is_active` BOOL.
قید: `UNIQUE (attribute_id, value)`.

### `products` (موجود — تغییر)
| ستون | وضعیت |
|---|---|
| `name`, `name_en`, `slug`, `sku`, `short_description`, `description` | حفظ |
| `price`, `sale_price`, `stock_quantity` | **حذف** از محصول |
| `brand` VARCHAR(150) | **حذف** → `brand_id` FK |
| `category_id` | حفظ (FK SET NULL) |
| `product_type_id` | **جدید** FK→product_types NOT NULL |
| `brand_id` | **جدید** FK→brands SET NULL |
| `status` | **جدید** VARCHAR(20) CHECK IN (`draft`,`active`,`archived`) DEFAULT `draft` |
| `is_featured`, `is_active`, `meta_title`, `meta_description` | حفظ |
| `requires_prescription` | **جدید** BOOL DEFAULT false (FR-OPT-04) |
| `published_at`, `archived_at` | **جدید** TIMESTAMPTZ NULL |
| `attributes_search` | **جدید** TEXT — متن تجمیعی ویژگی‌ها برای جست‌وجو |

ایندکس: `slug` (unique), ایندکس GIN روی `to_tsvector('simple', name || ...)`، ایندکس `(status, published_at DESC)`, `(category_id)`, `(brand_id)`, `(product_type_id)`.

**قاعده حذف:** `archived_at` برای آرشیو. حذف فیزیکی ممنوع است اگر محصول در `order_items` ارجاع شده باشد (BR-11).

### `product_attribute_values` (جدید)
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `product_id` | UUID | FK→products ON DELETE CASCADE |
| `attribute_id` | UUID | FK→attributes ON DELETE CASCADE |
| `value_text` | TEXT | برای `text` |
| `value_number` | NUMERIC(12,2) | برای `number`/`measurement` |
| `value_boolean` | BOOLEAN | برای `boolean` |
| `option_id` | UUID | FK→attribute_options، برای `select` |

قید: `UNIQUE (product_id, attribute_id)` برای ویژگی تک‌مقداری؛ پیاده‌سازی `multiselect` در جدول همراه `product_attribute_value_options`.

ایندکس: `(attribute_id, value_number)`, `(attribute_id, option_id)` — همان چیزی که فیلتر پویا (FR-SEARCH-03) روی آن کار می‌کند.

### `product_variants` (موجود — تغییر)
| ستون | وضعیت |
|---|---|
| `product_id`, `sku`, `name`, `is_active` | حفظ |
| `price`, `sale_price`, `stock_quantity` | **حذف** — قیمت به `prices`، موجودی به `inventory_items` |
| `attributes` JSON | **حفظ به‌عنوان Snapshot خواندنی**، اما منبع حقیقت `variant_option_values` |
| `image_url` | **حذف** → مدیای تنوع در `variant_media` |
| `barcode` | **جدید** VARCHAR(64) NULL |

### `variant_option_values` (جدید)
`variant_id` FK (CASCADE), `attribute_id` FK, `option_id` FK. PK مرکب `(variant_id, attribute_id)`.
قید یکتایی ترکیب تنوع: با یک ستون `option_signature` (مثل `color=black|size=52`) روی `product_variants` و `UNIQUE (product_id, option_signature)` — چون ایندکس یکتا روی چند سطر در PostgreSQL ممکن نیست (FR-CAT-10).

### `media_assets` (جدید)
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `storage_key` | VARCHAR(300) UNIQUE | مسیر داخلی تصادفی |
| `original_name` | VARCHAR(255) | فقط برای نمایش |
| `mime_type` | VARCHAR(100) | |
| `size_bytes` | BIGINT | |
| `width`, `height` | INT | |
| `checksum_sha256` | CHAR(64) | جلوگیری از آپلود تکراری |
| `variants` | JSONB | `{"thumb": {...}, "card": {...}, "full": {...}}` |
| `alt_text` | VARCHAR(250) | SEO / دسترس‌پذیری |
| `is_private` | BOOLEAN | نسخه چشم = true |
| `uploaded_by` | UUID FK→users SET NULL | |
| timestamps | | |

### `product_media`
`product_id` FK (CASCADE), `media_asset_id` FK (RESTRICT), `variant_id` FK NULL, `position` SMALLINT, `is_primary` BOOL.
ایندکس یکتای جزئی: `UNIQUE (product_id) WHERE is_primary`.

---

## ۵. دیکشنری جداول — pricing و inventory

### `prices`
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `variant_id` | UUID | FK→product_variants CASCADE |
| `amount` | NUMERIC(14,0) | قیمت فروش |
| `compare_at_amount` | NUMERIC(14,0) NULL | قیمت پیش از تخفیف برای نمایش «قیمت خط‌خورده» |
| `starts_at`, `ends_at` | TIMESTAMPTZ NULL | بازه اعتبار |
| `is_active` | BOOL | |

قید: `CHECK (amount >= 0)`, `CHECK (compare_at_amount IS NULL OR compare_at_amount >= amount)`.
ایندکس یکتای جزئی: `UNIQUE (variant_id) WHERE is_active` — یک قیمت فعال در هر لحظه. تاریخچه تغییر در `price_history` (FR-PRICE-05).

### `price_history`
`id`, `variant_id` FK, `old_amount`, `new_amount`, `changed_by` FK→users SET NULL, `reason` VARCHAR(200), `changed_at`.
**فقط افزودنی.** هیچ رکوردی ویرایش یا حذف نمی‌شود.

### `discounts` / `discount_targets` / `discount_redemptions`
| جدول | ستون‌های کلیدی |
|---|---|
| `discounts` | `id`, `code` VARCHAR(40) UNIQUE NULL (بدون کد = تخفیف خودکار), `title`, `kind` CHECK(`percent`,`amount`), `value` NUMERIC(14,2), `max_discount_amount` NULL, `min_order_amount` NULL, `scope` CHECK(`product`,`variant`,`category`,`brand`,`cart`,`site`), `starts_at`, `ends_at`, `usage_limit` INT NULL, `usage_limit_per_user` INT NULL, `usage_count` INT DEFAULT 0, `is_active` |
| `discount_targets` | `discount_id` FK CASCADE, `target_id` UUID, `target_type` VARCHAR(20) — بدون FK واقعی چون به چند جدول اشاره می‌کند؛ اعتبارسنجی در سرویس |
| `discount_redemptions` | `discount_id` FK, `user_id` FK, `order_id` FK, `amount` NUMERIC(14,0), `created_at` |

### `warehouses`
`id`, `code` VARCHAR(30) UNIQUE, `name`, `is_default` BOOL (ایندکس یکتای جزئی برای یک پیش‌فرض), `is_active`.
در MVP یک سطر: `MAIN`. ساختار برای آینده آماده است (CON-02).

### `inventory_items` — منبع حقیقت موجودی
| ستون | نوع | قید |
|---|---|---|
| `id` | UUID | PK |
| `variant_id` | UUID | FK→product_variants CASCADE, NOT NULL |
| `warehouse_id` | UUID | FK→warehouses RESTRICT, NOT NULL |
| `quantity_on_hand` | INT | NOT NULL DEFAULT 0, CHECK >= 0 |
| `quantity_reserved` | INT | NOT NULL DEFAULT 0, CHECK >= 0 |
| `low_stock_threshold` | INT | NOT NULL DEFAULT 0 |
| `updated_at` | TIMESTAMPTZ | NOT NULL |

قید: `UNIQUE (variant_id, warehouse_id)`, `CHECK (quantity_reserved <= quantity_on_hand)`.

**موجودی قابل فروش محاسبه می‌شود:** `quantity_on_hand - quantity_reserved` — به‌صورت `GENERATED ALWAYS AS ... STORED` تا در کوئری و ایندکس قابل استفاده باشد و امکان ناهماهنگی نداشته باشد.

### `inventory_movements` — دفتر گردش
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `inventory_item_id` | UUID | FK RESTRICT |
| `movement_type` | VARCHAR(20) | CHECK IN (`receipt`,`issue`,`adjustment`,`reservation`,`release`,`return`) |
| `quantity_delta` | INT | مثبت/منفی، CHECK <> 0 |
| `balance_after` | INT | موجودی فیزیکی پس از عملیات |
| `reason` | VARCHAR(200) | اجباری برای `adjustment` |
| `reference_type`, `reference_id` | VARCHAR | مثلاً `order` + UUID سفارش |
| `performed_by` | UUID | FK→users SET NULL |
| `created_at` | TIMESTAMPTZ | |

**فقط افزودنی.** هیچ رکورد گردش ویرایش یا حذف نمی‌شود (FR-INV-07). بازسازی موجودی از جمع `quantity_delta` همیشه باید با `quantity_on_hand` بخواند — این یکتست یکپارچگی در مجموعه تست است.

### `stock_reservations`
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `variant_id` | UUID | FK CASCADE |
| `warehouse_id` | UUID | FK |
| `quantity` | INT | CHECK > 0 |
| `status` | VARCHAR(20) | CHECK IN (`held`,`consumed`,`released`,`expired`) |
| `order_id` | UUID NULL | FK→orders SET NULL |
| `expires_at` | TIMESTAMPTZ | مهلت پرداخت |
| `created_at`, `closed_at` | TIMESTAMPTZ | |

ایندکس: `(status, expires_at)` برای worker آزادسازی.

---

## ۶. دیکشنری جداول — cart، orders، payments، shipping

### `carts` / `cart_items`
`carts`: `id`, `user_id` FK NULL, `anonymous_token` CHAR(36) NULL UNIQUE, `status` CHECK(`active`,`converted`,`abandoned`), `expires_at`, timestamps.
`cart_items`: `id`, `cart_id` FK CASCADE, `variant_id` FK RESTRICT, `quantity` INT CHECK > 0, `unit_price_snapshot` NUMERIC(14,0), `added_at`.
قید: `UNIQUE (cart_id, variant_id)`.

### `orders`
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `order_number` | VARCHAR(20) | UNIQUE، از SEQUENCE (`RO-1405-000123`) |
| `user_id` | UUID | FK→users RESTRICT, NOT NULL |
| `status` | VARCHAR(24) | CHECK — بخش ۶.۱ |
| `payment_status` | VARCHAR(16) | CHECK(`unpaid`,`pending`,`paid`,`refunded`,`partially_refunded`) |
| `subtotal_amount` | NUMERIC(14,0) | جمع آیتم‌ها پیش از تخفیف |
| `discount_amount` | NUMERIC(14,0) | |
| `shipping_amount` | NUMERIC(14,0) | |
| `total_amount` | NUMERIC(14,0) | |
| `paid_amount` | NUMERIC(14,0) | |
| `address_snapshot` | JSONB | گیرنده، تلفن، استان، شهر، کد پستی، متن آدرس |
| `customer_note` | TEXT | |
| `internal_note` | TEXT | فقط ادمین |
| `placed_at`, `paid_at`, `shipped_at`, `delivered_at`, `canceled_at` | TIMESTAMPTZ | |
| timestamps | | |

قید: `CHECK (total_amount = subtotal_amount - discount_amount + shipping_amount)`.
ایندکس: `(user_id, placed_at DESC)`, `(status)`, `(payment_status)`, `(placed_at DESC)`.

#### ۶.۱ وضعیت‌های سفارش

```
draft → awaiting_payment → paid → awaiting_prescription → prescription_review
      → in_lens_lab → ready_to_ship → shipped → delivered → completed
```

`canceled` و `refunded` جداگانه. وضعیت‌های `awaiting_prescription` تا `in_lens_lab` فقط برای سفارش دارای کالای طبی. انتقال مجاز در جدول `order_status_transitions` تعریف می‌شود (داده، نه `if` در کد).

### `order_items`
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `order_id` | UUID | FK CASCADE |
| `variant_id` | UUID | FK SET NULL (اگر محصول آرشیو شود) |
| `product_snapshot` | JSONB | نام، برند، ویژگی‌ها، تصویر، slug |
| `sku` | VARCHAR(100) | |
| `variant_label` | VARCHAR(200) | «مشکی / ۵۲» |
| `unit_price` | NUMERIC(14,0) | قیمت نهایی واحد در زمان ثبت |
| `quantity` | INT | CHECK > 0 |
| `line_discount` | NUMERIC(14,0) | |
| `line_total` | NUMERIC(14,0) | |
| `requires_prescription` | BOOL | |

**این جدول Snapshot است** (BR-05). تغییر نام یا قیمت محصول فردا، این رکورد را تغییر نمی‌دهد.

### `order_status_history`
`id`, `order_id` FK CASCADE, `from_status` NULL در ایجاد, `to_status`, `changed_by` FK SET NULL, `note`, `created_at`.
**فقط افزودنی.**

### `payments`
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `order_id` | UUID | FK RESTRICT |
| `gateway` | VARCHAR(30) | `zarinpal`, `saman`, `sandbox` |
| `amount` | NUMERIC(14,0) | |
| `status` | VARCHAR(20) | CHECK(`initiated`,`pending`,`verified`,`failed`,`canceled`,`refunded`) |
| `authority` | VARCHAR(128) | شناسه درگاه |
| `reference_id` | VARCHAR(128) | کد پیگیری بانکی |
| `idempotency_key` | VARCHAR(64) | UNIQUE |
| `verified_at` | TIMESTAMPTZ | |
| `payload` | JSONB | پاسخ خام درگاه برای حسابرسی |

قید: `UNIQUE (order_id) WHERE status = 'verified'` — جلوگیری از تأیید دوگانه (FR-PAY-05).

### `payment_attempts`
`id`, `payment_id` FK CASCADE, `attempt_no` SMALLINT, `request_payload` JSONB, `response_payload` JSONB, `result` VARCHAR(20), `error_code`, `created_at`.

### `refunds`
`id`, `payment_id` FK RESTRICT, `return_request_id` FK NULL, `amount`, `status` CHECK(`pending`,`done`,`failed`), `reference_id`, `created_at`, `completed_at`.

### `shipping_methods` / `shipping_rates` / `shipments`
`shipping_methods`: `id`, `code` UNIQUE (`post`,`tipax`,`tehran_courier`), `name`, `carrier` VARCHAR(30), `is_active`, `sort_order`.
`shipping_rates`: `id`, `method_id` FK CASCADE, `province` NULL (NULL = همه کشور), `city` NULL, `base_cost` NUMERIC(14,0), `per_kg_cost` NUMERIC(14,0) NULL, `free_over_amount` NUMERIC(14,0) NULL, `estimated_days_min/max` INT.
قید یکتایی: `UNIQUE (method_id, province, city)`.
`shipments`: `id`, `order_id` FK RESTRICT, `method_id` FK, `tracking_code` VARCHAR(64), `status` CHECK(`pending`,`picked_up`,`in_transit`,`delivered`,`returned`), `cost` NUMERIC(14,0), `shipped_at`, `delivered_at`.

---

## ۷. دیکشنری جداول — optical، support، returns، content، notifications، audit

### `eye_prescriptions` (داده حساس سلامت)
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | FK CASCADE |
| `order_id` | UUID | FK SET NULL NULL |
| `patient_name` | VARCHAR(150) | |
| `source` | VARCHAR(16) | CHECK(`manual`,`scan`,`optometrist`) |
| **چشم راست** | | `od_sph` NUMERIC(5,2), `od_cyl` NUMERIC(5,2), `od_axis` SMALLINT CHECK 0..180, `od_add` NUMERIC(4,2), `od_pd` NUMERIC(4,1) |
| **چشم چپ** | | `os_sph`, `os_cyl`, `os_axis`, `os_add`, `os_pd` با همان انواع |
| `scan_media_id` | UUID | FK→media_assets, `is_private=true` |
| `consent_given_at` | TIMESTAMPTZ | NOT NULL — FR-OPT-03 |
| `review_status` | VARCHAR(20) | CHECK(`pending`,`approved`,`rejected`,`needs_correction`) |
| `reviewed_by` | UUID | FK→users SET NULL |
| `reviewed_at`, `review_note` | | |
| `retention_until` | DATE | سیاست نگهداری |
| timestamps | | |

قیدها: `od_sph`/`os_sph` BETWEEN −30 AND +30؛ `axis` BETWEEN 0 AND 180.

### `prescription_reviews`
`id`, `prescription_id` FK CASCADE, `reviewer_id` FK, `decision` VARCHAR(20), `note` TEXT, `created_at`. فقط افزودنی — تاریخچه بررسی حفظ می‌شود.

### `tickets` / `ticket_messages` / `chat_sessions` / `chat_messages`
`tickets`: `id`, `ticket_number` UNIQUE, `user_id` FK, `order_id` FK NULL, `subject` VARCHAR(200), `priority` CHECK(`low`,`normal`,`high`), `status` CHECK(`open`,`pending`,`answered`,`closed`), `assigned_to` FK NULL, `rating` SMALLINT NULL CHECK 1..5, timestamps.
`ticket_messages`: `id`, `ticket_id` CASCADE, `sender_id` FK NULL (NULL = سیستم), `body` TEXT, `is_internal` BOOL, `created_at`.
`chat_sessions`: `id`, `user_id` FK NULL, `assigned_to` FK NULL, `status` CHECK(`waiting`,`active`,`closed`), `started_at`, `closed_at`, `converted_ticket_id` FK NULL.
`chat_messages`: `id`, `session_id` CASCADE, `sender_id` FK NULL, `body` TEXT, `attachment_media_id` FK NULL, `read_at`, `created_at`.

### `return_requests` / `return_items`
`return_requests`: `id`, `return_number` UNIQUE, `order_id` FK, `user_id` FK, `kind` CHECK(`cancel`,`return`,`refund`), `status` CHECK(`submitted`,`under_review`,`approved`,`rejected`,`processing`,`completed`), `reason` TEXT, `attachments` JSONB (شناسه مدیا), `refund_amount` NUMERIC(14,0), `reviewed_by` FK, `internal_note` TEXT, timestamps.
`return_items`: `id`, `return_request_id` CASCADE, `order_item_id` FK, `quantity` INT, `reason` VARCHAR(200).
`return_status_history`: مثل تاریخچه سفارش.

### `reviews` (V1 — جدول‌ها از ابتدا ساخته می‌شوند)
`reviews`: `id`, `product_id` FK, `order_item_id` FK NULL, `user_id` FK, `rating` SMALLINT CHECK 1..5, `title` VARCHAR(150), `body` TEXT, `status` CHECK(`pending`,`approved`,`rejected`), `is_verified_purchase` BOOL, `admin_reply` TEXT, `published_at`, timestamps.
قید: `UNIQUE (order_item_id)` — یک نظر برای هر آیتم خرید.
`review_media`, `review_reports`.

### `wishlist_items` (MVP)
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | FK→users CASCADE, NOT NULL |
| `product_id` | UUID | FK→products CASCADE, NOT NULL |
| `created_at` | TIMESTAMPTZ | |

قید: `UNIQUE (user_id, product_id)`. ایندکس `(user_id, created_at DESC)`.
اگر محصول آرشیو شود، سطر باقی می‌ماند و در UI با برچسب «ناموجود» نمایش داده می‌شود — حذف خودکار باعث از دست رفتن انتخاب کاربر بی‌اطلاع او می‌شود.

### `comparison_sessions` (MVP — بدون نیاز به ورود)
| ستون | نوع | توضیح |
|---|---|---|
| `id` | UUID | PK |
| `anonymous_token` | CHAR(36) | UNIQUE NOT NULL |
| `product_ids` | UUID[] | حداکثر ۴ عنصر |
| `updated_at` | TIMESTAMPTZ | |

مقایسه به‌صورت پیش‌فرض سمت کلاینت (localStorage) نگه داشته می‌شود و این جدول فقط برای کاربر واردشده و همگام‌سازی بین دستگاه‌ها استفاده می‌شود. قاعده مهم: **حداکثر ۴ محصول** و **همه از یک نوع محصول** — دو محصول با نوع متفاوت ویژگی‌های قابل مقایسه یکسان ندارند. اعتبارسنجی در سرویس.

### `content` — `pages`, `banners`, `menus`, `menu_items`, `articles`
`pages`: `id`, `slug` UNIQUE, `title`, `body`(HTML پاک‌شده), `status` CHECK(`draft`,`published`), `meta_title`, `meta_description`, `canonical_path`, `published_at`.
`banners`: `id`, `title`, `media_id` FK, `link_url`, `position` VARCHAR(30), `sort_order`, `starts_at`, `ends_at`, `is_active`.
`articles`: مثل `pages` + `category_id`, `excerpt`, `cover_media_id`, `reading_time`.
`menus`: `id`, `code` UNIQUE, `title`. `menu_items`: `id`, `menu_id` CASCADE, `parent_id` self, `label`, `url`, `sort_order`, `is_active`.

### `notification_templates` / `outbox_messages`
`notification_templates`: `id`, `code` VARCHAR(60) UNIQUE (مثل `order.paid`), `channel` CHECK(`sms`,`email`,`inapp`), `subject`, `body` (با placeholder `{order_number}`), `is_active`.
`outbox_messages`: `id`, `template_code`, `channel`, `recipient` VARCHAR(254), `payload` JSONB, `status` CHECK(`pending`,`sent`,`failed`,`skipped`), `attempts` SMALLINT, `scheduled_at`, `sent_at`, `last_error`. ایندکس `(status, scheduled_at)`.

### `settings`
`key` VARCHAR(100) PK, `value` JSONB, `group` VARCHAR(50), `updated_at`, `updated_by`.

### `audit_logs`
`id`, `actor_id` FK SET NULL, `actor_type` CHECK(`user`,`system`), `action` VARCHAR(80), `entity_type` VARCHAR(60), `entity_id` UUID, `changes` JSONB (`{field: [old, new]}`), `ip_address`, `user_agent`, `created_at`.
ایندکس: `(entity_type, entity_id)`, `(actor_id, created_at DESC)`, `(created_at DESC)`. فقط افزودنی.

---

## ۸. نمودار روابط کلیدی سفارش و موجودی

```mermaid
erDiagram
    cart_items }o--|| product_variants : references
    orders ||--o{ order_items : has
    order_items }o--o| product_variants : snapshot_from
    product_variants ||--o{ inventory_items : stocked_as
    inventory_items ||--o{ inventory_movements : journal
    product_variants ||--o{ stock_reservations : held_by
    orders ||--o{ stock_reservations : owns
    orders ||--o{ payments : paid_by
    payments ||--o{ payment_attempts : logs
    orders ||--o{ shipments : shipped_by
    orders ||--o{ return_requests : may_return
    return_requests ||--o{ return_items : contains
    return_items }o--|| order_items : refers
    orders ||--o{ eye_prescriptions : may_use
```

### چرا `order_items` به `variant_id` وابسته نیست
`variant_id` با `ON DELETE SET NULL` ثبت می‌شود. اگر محصول حذف یا آرشیو شود، سفارش قدیمی دست‌نخورده می‌ماند چون همه اطلاعات لازم در `product_snapshot` هست. این همان مکانیزمی است که BR-05 و BR-11 را هم‌زمان تأمین می‌کند.

---

## ۹. نقشه مهاجرت از schema فعلی

بدون بازنویسی مایگریشن‌های موجود. زنجیره جدید:

| # | Revision جدید | محتوا |
|---|---|---|
| M1 | `m1_identity` | `users`, `roles`, `permissions`, `role_permissions`, `user_roles`, `sessions`, `otp_codes`, `addresses` |
| M2 | `m2_media` | `media_assets`, `product_media` |
| M3 | `m3_catalog_types` | `brands`, `product_types`, `attributes`, `attribute_options` |
| M4 | `m4_catalog_products` | افزودن `product_type_id`, `brand_id`, `status`, `requires_prescription` به `products`؛ ساخت `product_attribute_values`, `variant_option_values`, `option_signature` |
| M5 | `m5_pricing` | `prices`, `price_history`, `discounts`, `discount_targets`, `discount_redemptions` |
| M6 | `m6_inventory` | `warehouses`, `inventory_items`, `inventory_movements`, `stock_reservations` |
| M7 | `m7_orders` | `carts`, `cart_items`, `orders`, `order_items`, `order_status_history` |
| M8 | `m8_payments_shipping` | `payments`, `payment_attempts`, `refunds`, `shipping_methods`, `shipping_rates`, `shipments` |
| M9 | `m9_optical` | `eye_prescriptions`, `prescription_reviews` |
| M10 | `m10_support_returns` | `tickets`, `ticket_messages`, `chat_sessions`, `chat_messages`, `return_requests`, `return_items`, `return_status_history` |
| M11 | `m11_content_notify_audit` | `pages`, `banners`, `menus`, `menu_items`, `articles`, `notification_templates`, `outbox_messages`, `settings`, `audit_logs`, `wishlist_items`, `comparison_sessions` |
| M12 | `m12_views_and_stats` | `reviews`, `review_media`, `review_reports` (ساخت ساختار، فعال‌سازی در V1) |
| M13 | `m13_drop_legacy_stock` | حذف `products.stock_quantity`, `products.sale_price`, `products.brand`, `product_variants.stock_quantity`, `product_variants.sale_price`, `product_variants.image_url` — **فقط پس از مهاجرت داده** |

**ترتیب امن:** M13 آخرین مایگریشن است. در M6 داده‌های موجود به `inventory_items` منتقل می‌شوند و در M13 ستون قدیمی حذف می‌شود. در این ترتیب هیچ داده‌ای از دست نمی‌رود و اگر لازم شد، `downgrade` هر مایگریشن مستقل کار می‌کند.

نکته: `M13` همچنین `product_variants.attributes` را به‌عنوان ستون `jsonb` حفظ می‌کند (برای خواندن سریع) ولی `variant_option_values` منبع حقیقت می‌شود.

---

## ۱۰. ایندکس‌های حیاتی و دلیلشان

| جدول | ایندکس | چرا |
|---|---|---|
| `products` | GIN روی tsvector نام + برند + ویژگی | جست‌وجوی فارسی FR-SEARCH-01 |
| `product_attribute_values` | `(attribute_id, option_id)` و `(attribute_id, value_number)` | فیلتر پویا |
| `inventory_items` | `(variant_id, warehouse_id)` unique | جلوگیری از دو سطر موجودی برای یک SKU |
| `inventory_movements` | `(inventory_item_id, created_at DESC)` | کارت گردش و بازیابی موجودی |
| `stock_reservations` | `(status, expires_at)` | worker آزادسازی |
| `orders` | `(user_id, placed_at DESC)`, `(status)` | «سفارش‌های من» و صف ادمین |
| `payments` | `idempotency_key` unique | جلوگیری از پرداخت دوگانه |
| `outbox_messages` | `(status, scheduled_at)` | worker اعلان |
| `audit_logs` | `(entity_type, entity_id)`, `(created_at DESC)` | بررسی تغییرات |

---

## ۱۱. واحد پول

طرح بالا فرض می‌کند مبالغ به **تومان** و به‌صورت عدد صحیح ذخیره می‌شوند (`NUMERIC(14,0)`). این تصمیم با الزام سند («واحد نمایش قیمت: تومان») هم‌راستا است و از خطای گرد کردن در مبالغ جلوگیری می‌کند. اگر در آینده نیاز به ریال پیش بیاید، `NUMERIC(18,0)` و ضرب در ۱۰ تنها تغییر لازم است؛ ساختار جداول دست‌نخورده می‌ماند.
