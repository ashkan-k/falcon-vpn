<?php

return [
    /*
     * اتصال به مرکز تماس ابری نواتل (CCaaS 2.4.2 + CRM API 2.2)
     * توکن و ApiKey از پنل نواتل دریافت می‌شود؛ در صفحهٔ «اتصال به نواتل» هم قابل ویرایش است.
     */
    'enabled' => env('NOVATEL_ENABLED', false),

    // توکن احراز هویت برای همهٔ فراخوانی‌های خروجی
    'token' => env('NOVATEL_TOKEN', ''),

    // کلید اعتبارسنجی وب‌هوک‌های ورودی (هدر ApiKey)
    'api_key' => env('NOVATEL_API_KEY', ''),

    // نام مستأجر (tenant) در مسیر گزارش‌های CDR
    'tenant' => env('NOVATEL_TENANT', ''),

    // شمارهٔ ادمین مرکز تلفن برای Click-to-Dial
    'admin_phone' => env('NOVATEL_ADMIN_PHONE', ''),

    // حالت آزمایشی: بدون توکن واقعی، پاسخ‌های نمونه تولید می‌شود تا جریان کار قابل تست باشد
    'sandbox' => env('NOVATEL_SANDBOX', true),

    'timeout' => (int) env('NOVATEL_TIMEOUT', 20),

    'base' => [
        'cdr' => env('NOVATEL_CDR_URL', 'https://navaphone.com/cdr/api'),
        'ipbx' => env('NOVATEL_IPBX_URL', 'https://navaphone.com/ipbx/api'),
        'people' => env('NOVATEL_PEOPLE_URL', 'https://navaphone.com/ci-biz/api/v1'),
        'lead' => env('NOVATEL_LEAD_URL', 'https://navaphone.com/lead/api/v1'),
        'ticket' => env('NOVATEL_TICKET_URL', 'https://navaphone.com/ticket/api/v1'),
    ],
];
