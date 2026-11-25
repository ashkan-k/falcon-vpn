# فاز ۲ — مدلدامنه، مایگریشنها و داده دمو

## هدف
پیادهمدلهای موردنیاز CRM و مرکز تماس، روابط میان آنها و داده دموی واقعی فارسی برای تست تمامی ماژولها.

## جداول ایجادشده

| گروه | جداول |
|---|---|
| کاربران | `users` |
| مشتریان | `customers`, `customer_contacts` |
| درخواستها | `requests`, `request_messages`, `request_attachments`, `request_histories` |
| شکایات | `complaints`, `complaint_followups` |
| تماسها | `calls`, `ivr_menus` |
| حاکمیت | `satisfaction_surveys`, `sla_policies`, `kpi_snapshots`, `audit_logs`, `retention_policies`, `app_settings`, `notifications` |

فایلها: [مایگریشن مشتریان](../backend/database/migrations/2026_11_23_000002_create_customers_tables.php)، [درخواستها](../backend/database/migrations/2026_11_23_000003_create_requests_tables.php)، [شکایات](../backend/database/migrations/2026_11_23_000004_create_complaints_tables.php)، [تماسها](../backend/database/migrations/2026_11_23_000005_create_calls_tables.php)، [حاکمیت](../backend/database/migrations/2026_11_23_000006_create_governance_tables.php).

## مدلها
تمامی مدلها در [app/Models](../backend/app/Models) قرار دارند. `CrmRequest` با جدول `requests` نگاشت شده تا از برخورد با نام رزروشده جلوگیری شود. روابط اصلی: مشتری ← درخواستها/شکایات/تماسها/نظرسنجیها، تماس ← نظرسنجی، درخواست ← رشته پیامها و تاریخچه.

## داده دمو
[DatabaseSeeder.php](../backend/database/seeders/DatabaseSeeder.php) مقادیر زیر را ایجاد میکند:

| موجودیت | تعداد |
|---|---|
| کاربر | ۸ |
| مشتری | ۲۴ |
| درخواست | ۴۸ |
| شکایت | ۱۶ |
| تماس | ۶۴ |
| نظرسنجی | ۱۶ |
| منوی IVR | ۷ |
| سیاست SLA | چندین |
| KPI snapshot | ۱۰ |
| لاگ ممیزی، سیاست نگهداری، تنظیمات و اعلان | کامل |

دادهها شامل نامهای فارسی، کدهای`REQ-` / `CMP-` / `CALL-`، مسیر IVR، SLA، امتیاز رضایت و تاریخهای شمسی قابل نمایش هستند.

## لینک مستقیم صفحاتی که از این داده تغذیه میشوند
- [درخواستها](http://127.0.0.1:5174/crm/requests)
- [شکایات](http://127.0.0.1:5174/crm/complaints)
- [مشتریان](http://127.0.0.1:5174/crm/customers)
- [نمای ۳۶۰ مشتری](http://127.0.0.1:5174/crm/customers/1)

## نتایج بررسی توسعهدهنده
- `php artisan migrate:fresh --seed` بدون خطا.
- شمارشها: `users=8 customers=24 reqs=48 complaints=16 calls=64 surveys=16`.
- جدول درخواستها ۱۰ ردیف در صفحه اول، مشتریان ۸ ردیف و شکایات ۱۰ ردیف نمایش دادند.
- صفحه نمای ۳۶۰ مشتری عملکرد تبها و تاریخچه را با داده واقعی نشان داد.

## مستندات تست
- ویدیو: [phase-2-domain-data.webm](videos/phase-2-domain-data.webm)
- اسکرین: [requests](screenshots/requests.png) · [customers](screenshots/customers.png)
- چکلیست دستی: [phase-2-manual-visual-test.md](phase-2-manual-visual-test.md)
