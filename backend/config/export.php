<?php

return [
    /*
     * مسیر مرورگر برای ساخت PDF فارسی.
     * روی ویندوز به‌صورت خودکار Chrome یا Edge پیدا می‌شود؛ در سرور لینوکس می‌توانید
     * مسیر chromium/google-chrome را در .env با EXPORT_CHROME_BIN تنظیم کنید.
     */
    'chrome_bin' => env('EXPORT_CHROME_BIN'),
];
