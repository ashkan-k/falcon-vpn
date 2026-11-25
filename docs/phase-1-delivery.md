# فاز ۱ — اسکفولد پروژه، احراز هویت و پوسته پنل

## هدف
ایجاد زیرساخت کامل Laravel + React بر اساس الگوی کدنویسی و چیدمان پروژه مرجع FinoTi، با هویت بصری فینوپال، پشتیبانی RTL و احراز هویت Sanctum.

## موارد تحویلشده

### بکاند
- [composer.json](../backend/composer.json) — Laravel 12 + Sanctum.
- [.env](../backend/.env) — SQLite، localities فارسی، حافظه و صف محلی.
- [bootstrap/app.php](../backend/bootstrap/app.php) — فعالسازی مسیرهای API و ثبت میانافزار `crm.perm`.
- [routes/api.php](../backend/routes/api.php) — تمامی مسیرها تحت `/api/v1`.
- [ApiResponse.php](../backend/app/Http/Controllers/Api/Crm/ApiResponse.php) — قالب پاسخ یکپارچه `success/data/meta/error`.
- [EnsureCrmPermission.php](../backend/app/Http/Middleware/EnsureCrmPermission.php) — بررسی مجوز ماژولی.

### فرانت
- [package.json](../frontend/package.json) — React 19، Vite 6، TypeScript، Tailwind 4.
- [vite.config.ts](../frontend/vite.config.ts) — پورت ۵۱۷۴ و پروکسی `/api` و `/storage` به پورت ۸۰۱۰.
- [index.css](../frontend/src/index.css) — توکن رنگ آبی فینوپال، RTL-safe table، انیمیشن و فوکوس.
- [store.tsx](../frontend/src/lib/store.tsx) — تم، جهت چیدمان، مسیر، پالپت فرمان و toast.
- [layout.tsx](../frontend/src/admin/layout.tsx) — سایدبار، تاپبار، Breadcrumb، Command Palette و `PageHead`.
- [ui.tsx](../frontend/src/components/ui.tsx) — کتابخانه کامپوننتهای مشترک.
- [icons.tsx](../frontend/src/components/icons.tsx) — مجموعه آیکونهای SVG خطی.
- [api.ts](../frontend/src/lib/api.ts) — ذخیره نشست، فراخوانی API و fallback دموی محلی.
- [LoginPage.tsx](../frontend/src/pages/LoginPage.tsx) — صفحه ورود با اعتبار آزمایشی پرشده.

## لینک مستقیم صفحات
- ورود: http://127.0.0.1:5174/crm/login
- نمای کلی: http://127.0.0.1:5174/crm/dashboard

## نحوه تایید
1. باز کردن لینک ورود؛ ایمیل و رمز آزمایشی از قبل پر شدهاند.
2. کلیک «ورود به سامانه»؛ نشست Sanctum در `localStorage` ذخیره و به داشبورد هدایت میشود.
3. بررسی سایدبار ۵ گروه و ۱۴ آیتم، تاپبار، پالپت فرمان (`Ctrl+K`) و تغییر تم.
4. مشاهده اتصال زنده به سرویس CRM در نوار Status داشبورد.

## نتایج بررسی توسعهدهنده
- `npm run build` موفق (بدون خطای TypeScript).
- ورود با `m.jafari@finopal.ir / secret123` موفق و توکن bearer صادر شد.
- pageload داشبورد بدون خطای Console.
- پاسخ API شامل `meta.request_id` و `error: null` است.

## مستندات تست
- ویدیو: [phase-1-scaffold-auth.webm](videos/phase-1-scaffold-auth.webm)
- اسکرین: [login/shell](screenshots/dashboard.png)
- چکلیست دستی: [phase-1-manual-visual-test.md](phase-1-manual-visual-test.md)

## یادداشت
رنگ سبز پروژه مرجع FinoTi به آبی سازمانی فینوپال تغییر یافته است؛ ساختار کامپوننتها، نحوه routing و رفتار پوسته مطابق مرجع حفظ شده است.
