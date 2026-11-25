# Fino-CRM — مرکز تماس و ارتباط با مشتریان فینوپال

سیستم مدیریت ارتباط با مشتریان (CRM) و مرکز تماس، شامل پروندهٔ ۳۶۰ درجهٔ مشتری، مدیریت درخواست و شکایت، تلفن گویا (IVR)، نظرسنجی رضایت، پایگاه دانش، منابع انسانی مرکز تماس، برون‌سپاری و خودارزیابی امنیت، و نقشهٔ انطباق با سند ۳۰ بندی الزامات.

- **بک‌اند:** Laravel 12 (PHP 8.2) + SQLite
- **فرانت‌اند:** React 19 + Vite 6 + TypeScript + Tailwind
- **احراز هویت:** Laravel Sanctum (توکن) + کنترل دسترسی نقش‌محور (RBAC)
- **زبان رابط کاربری:** فارسی، راست‌به‌چپ، تاریخ شمسی

## اجرا

```bash
# ۱) بک‌اند
cd backend
composer install
cp .env.example .env
php artisan key:generate
php artisan migrate:fresh --seed
php artisan serve --host=127.0.0.1 --port=8010

# ۲) فرانت‌اند (ترمینال جداگانه)
cd frontend
npm install
npm run dev -- --port 5174
```

سامانه: `http://127.0.0.1:5174/crm/login`

| نقش | ایمیل | رمز |
|-----|-------|-----|
| مدیر ارشد | `m.jafari@finopal.ir` | `secret123` |
| کارشناس مرکز تماس | `s.mohammadi@finopal.ir` | `secret123` |

## ساختار

```
backend/    API، مدل‌ها، مهاجرت‌ها و دادهٔ نمونه
frontend/   رابط کاربری React (صفحات در src/pages، کتابخانهٔ UI در src/components)
docs/       گزارش‌های تحویل، تست‌های دستی، ویدیوها و تصاویر
.tools/     اسکریپت‌های تست خودکار (Playwright) و ابزارهای داده
```

## صفحات

| گروه | مسیرها |
|------|--------|
| کلیات | `/crm/dashboard` |
| ارتباط با مشتری | `/crm/requests` · `/crm/complaints` · `/crm/customers` |
| مرکز تماس | `/crm/calls` · `/crm/ivr` · `/crm/surveys` |
| گزارش و تحلیل | `/crm/reports` (شامل تب «شاخص‌های عملیاتی») |
| حاکمیت | `/crm/knowledge` · `/crm/workforce` · `/crm/outsourcing` |
| مدیریت و انطباق | `/crm/users` · `/crm/audit` · `/crm/integrations` · `/crm/settings` · `/crm/compliance` (شامل تب «نگهداری سوابق») |

## آزمون‌های خودکار

```bash
node .tools/api-crud2.mjs     # ۴۰ تست CRUD از طریق API
node .tools/crud-probe.mjs    # ۱۶ سناریو CRUD از طریق رابط کاربری
node .tools/ui-sweep.mjs      # پیمایش ۱۶ صفحه + کلیک روی اکشن‌ها (۳۳ سنجه)
node .tools/export-test.mjs   # ۴۲ تست خروجی اکسل/PDF/CSV
node .tools/novatel-test.mjs  # ۱۱ تست اتصال نواتل (وب‌هوک، ضبط، کلیک‌تو‌دایال، همگام‌سازی)
node .tools/clause-audit.mjs  # شاهد داده برای ۳۰ بند شاپرک
node .tools/date-scan.mjs     # اسکن تاریخ میلادی
node .tools/latin-scan.mjs    # اسکن واژه‌های انگلیسی در همهٔ صفحه‌ها و تب‌ها
```

نیازمند اجرای هم‌زمان بک‌اند روی `8010` و فرانت‌اند روی `5174`.

## وضعیت پذیرش (آخرین دور)

| سنجه | نتیجه |
|------|-------|
| تست CRUD از طریق API | ۴۰ از ۴۰ |
| تست CRUD از طریق رابط کاربری | ۱۶ از ۱۶ |
| خطای HTTP/جاوااسکریپت | صفر |
| واژهٔ انگلیسی شمارشی در صفحات | صفر |
| تاریخ میلادی در صفحات | صفر |

گزارش کامل و ویدیوها در [DELIVERY.md](DELIVERY.md).
