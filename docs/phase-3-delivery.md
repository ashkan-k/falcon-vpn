# فاز ۳ — API، احراز هویت، RBAC و ممیزی

## هدف
ارائه رابط برنامهنویسی امن و یکپارچه برای تمامی ماژولها، با تفکیک دسترسی براساس نقش و ثبت تمامی تغییرات حساس.

## مسیرهای API
[routes/api.php](../backend/routes/api.php) — ۴۱ روت تحت `/api/v1`:

| گروه | اندپوینتها |
|---|---|
| احراز هویت | `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` |
| داشبورد | `GET /dashboard` |
| درخواستها | `GET/POST /requests`, `GET /requests/{id}`, `POST /requests/{id}/status`, `/assign`, `/reply`, `GET /history` |
| شکایات | `GET /complaints`, `GET /complaints/{id}`, `POST /status`, `POST /followup` |
| مشتریان | `GET/POST /customers`, `GET/PUT /customers/{id}` |
| تماسها | `GET/POST /calls`, `GET /calls/{id}` |
| IVR | `GET /ivr`, `PUT /ivr/{id}` |
| نظرسنجی | `GET/POST /surveys`, `POST /surveys/{id}/followup` |
| گزارشها | `GET /reports/series`, `/summary`, `/export` |
| شاخصها | `GET /kpi` |
| مدیریت | `GET/POST /users`, `PUT /users/{id}`, `GET /audit-logs`, `GET/PUT /settings`, `GET /retention`, `GET /compliance` |
| اعلانها | `GET /notifications`, `POST /notifications/read-all` |

## امنیت و مجوز
- [AuthController.php](../backend/app/Http/Controllers/Api/Crm/AuthController.php) — صدور توکن Sanctum و بازگشت نقش + دسترسیها.
- [EnsureCrmPermission.php](../backend/app/Http/Middleware/EnsureCrmPermission.php) — مسدودسازی 403 برای ماژولهای غیرمجاز.
- [User.php](../backend/app/Models/User.php) — نقشها: `super_admin`, `crm_manager`, `supervisor`, `agent`, `qa`, `auditor`.
- [AuditLogger.php](../backend/app/Services/Audit/AuditLogger.php) — ثبت کننده، اقدام، موجودیت، هدف، IP، User-Agent و متادیتا.

## قالب پاسخ
```json
{
  "success": true,
  "data": {},
  "meta": { "request_id": "uuid" },
  "error": null
}
```

## لینک مستقیم صفحات مرتبط
- [کاربران و دسترسیها](http://127.0.0.1:5174/crm/users)
- [لاگ ممیزی](http://127.0.0.1:5174/crm/audit)
- [گزارشها](http://127.0.0.1:5174/crm/reports)

## نتایج بررسی توسعهدهنده
- `php artisan route:list` → ۴۱ روت ثبتشده.
- ورود موفق و توکن bearer معتبر.
- ۱۴ اندپوینت اصلی GET با وضعیت `200` و envelope معتبر پاسخ دادند.
- خطای SQLite `TIMESTAMPDIFF` و `strftime` به محاسبه PHP جایگزین شد.
- XMLHttpRequestها از طریق پروکسی Vite بدون خطای CORS انجام شدند.

## مستندات تست
- ویدیو: [phase-3-api-rbac.webm](videos/phase-3-api-rbac.webm)
- اسکرین: [users](screenshots/users.png) · [audit](screenshots/audit.png)
- چکلیست دستی: [phase-3-manual-visual-test.md](phase-3-manual-visual-test.md)
