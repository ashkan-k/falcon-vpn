<?php

namespace App\Services\Novatel;

use App\Models\AppSetting;

/**
 * تنظیمات نواتل: مقدار ذخیره‌شده در جدول تنظیمات اولویت دارد، سپس .env و config.
 * کلیدها: novatel_token, novatel_api_key, novatel_tenant, novatel_admin_phone, novatel_enabled, novatel_sandbox
 */
class NovatelSettings
{
    private array $cache = [];

    public function get(string $key, mixed $default = null): mixed
    {
        if (array_key_exists($key, $this->cache)) {
            return $this->cache[$key];
        }

        $row = AppSetting::query()->where('key', $key)->first();
        $value = $row?->value;

        if ($value === null || $value === '') {
            $value = config('novatel.'.str_replace('novatel_', '', $key), $default);
        }

        return $this->cache[$key] = $value;
    }

    public function set(string $key, mixed $value, ?string $label = null): void
    {
        AppSetting::query()->updateOrCreate(
            ['key' => $key],
            [
                'label' => $label ?? $this->labels()[$key] ?? $key,
                'value' => is_bool($value) ? ($value ? '1' : '0') : (string) $value,
                'category' => 'novatel',
            ]
        );
        $this->cache[$key] = $value;
    }

    public function token(): string
    {
        return trim((string) $this->get('novatel_token', ''));
    }

    public function apiKey(): string
    {
        return trim((string) $this->get('novatel_api_key', ''));
    }

    public function tenant(): string
    {
        return trim((string) $this->get('novatel_tenant', ''));
    }

    public function adminPhone(): string
    {
        return trim((string) $this->get('novatel_admin_phone', ''));
    }

    public function enabled(): bool
    {
        return filter_var($this->get('novatel_enabled', false), FILTER_VALIDATE_BOOLEAN);
    }

    /** آدرس عمومی سامانه برای ثبت در پنل نواتل (مثلاً https://crm.example.ir) */
    public function webhookBase(): string
    {
        return rtrim(trim((string) $this->get('novatel_webhook_base', '')), '/');
    }

    public function sandbox(): bool
    {
        return filter_var($this->get('novatel_sandbox', true), FILTER_VALIDATE_BOOLEAN);
    }

    /** وضعیت قابل نمایش (توکن مخفی) */
    private function labels(): array
    {
        return [
            'novatel_token' => 'توکن نواتل',
            'novatel_api_key' => 'کلید وب‌هوک نواتل',
            'novatel_tenant' => 'نام مستأجر (Tenant)',
            'novatel_admin_phone' => 'شمارهٔ ادمین مرکز تلفن',
            'novatel_enabled' => 'فعال بودن اتصال نواتل',
            'novatel_sandbox' => 'حالت آزمایشی نواتل',
            'novatel_webhook_base' => 'آدرس عمومی سامانه برای وب‌هوک',
        ];
    }

    public function publicState(): array
    {
        $token = $this->token();

        return [
            'enabled' => $this->enabled(),
            'sandbox' => $this->sandbox(),
            'configured' => $token !== '',
            'token_masked' => $token === '' ? '' : substr($token, 0, 4).'••••••'.substr($token, -3),
            'api_key_masked' => $this->apiKey() === '' ? '' : substr($this->apiKey(), 0, 3).'••••',
            'tenant' => $this->tenant(),
            'admin_phone' => $this->adminPhone(),
            'webhook_base' => $this->webhookBase(),
        ];
    }
}
