<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\AppSetting;
use App\Models\Call;
use App\Models\Customer;
use App\Models\User;
use App\Services\Novatel\CallSync;
use App\Services\Novatel\NovatelClient;
use App\Services\Novatel\NovatelException;
use App\Services\Novatel\NovatelSettings;
use App\Services\Audit\AuditLogger;
use App\Support\Jalali;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

/**
 * اتصال به مرکز تماس ابری نواتل — CCaaS 2.4.2 و CRM API 2.2
 * بند ۵-۱-۲ (ضبط مکالمات) و ۵-۱-۱۰ (ثبت مغایرت تماس) با این اتصال پوشش داده می‌شود.
 */
class IntegrationController extends Controller
{
    use ApiResponse;

    public function __construct(
        private NovatelClient $client,
        private NovatelSettings $settings,
        private CallSync $sync,
    ) {}

    /** وضعیت اتصال + آمار محلی */
    public function show(): JsonResponse
    {
        $calls = Call::query();
        $lastSync = AppSetting::query()->where('key', 'novatel_last_sync')->value('value');

        // آدرس عمومی سامانه: مقدار تنظیمات مقدم است تا وبه‌وک با دامنهٔ واقعی ثبت شود
        $base = $this->settings->webhookBase() !== ''
            ? $this->settings->webhookBase()
            : rtrim((string) config('app.url', 'http://127.0.0.1:8000'), '/');

        return $this->ok([
            'settings' => $this->settings->publicState(),
            'mode' => $this->client->isSandbox() ? 'sandbox' : ($this->client->isConfigured() ? 'live' : 'off'),
            'stats' => [
                'calls_total' => (clone $calls)->count(),
                'calls_from_provider' => (clone $calls)->whereNotNull('provider_id')->count(),
                'recordings' => (clone $calls)->whereNotNull('recording_file')->count(),
                'customers_linked' => (clone $calls)->whereNotNull('customer_id')->count(),
                'operators_mapped' => User::query()->whereNotNull('mobile')->count(),
                'last_sync' => $lastSync ? Jalali::dateTime($lastSync) : null,
            ],
            'webhooks' => [
                'ringing' => $base.'/api/v1/webhooks/novatel/voip/ringing',
                'answer' => $base.'/api/v1/webhooks/novatel/voip/answer',
                'hangup' => $base.'/api/v1/webhooks/novatel/voip/endcall',
                'header' => 'ApiKey',
            ],
            'operators' => $this->localOperators(),
        ]);
    }

    /** ذخیرهٔ تنظیمات اتصال */
    public function update(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'token' => ['nullable', 'string', 'max:400'],
            'api_key' => ['nullable', 'string', 'max:200'],
            'tenant' => ['nullable', 'string', 'max:120'],
            'admin_phone' => ['nullable', 'string', 'max:30'],
            'webhook_base' => ['nullable', 'string', 'max:200'],
            'enabled' => ['sometimes', 'boolean'],
            'sandbox' => ['sometimes', 'boolean'],
        ]);

        // فقط مقادیر ارسال‌شده و غیرخالی ذخیره می‌شوند تا توکن قبلی پاک نشود
        foreach (['token' => 'novatel_token', 'api_key' => 'novatel_api_key', 'tenant' => 'novatel_tenant', 'admin_phone' => 'novatel_admin_phone', 'webhook_base' => 'novatel_webhook_base'] as $field => $key) {
            if (array_key_exists($field, $data) && $data[$field] !== null && $data[$field] !== '') {
                $this->settings->set($key, trim((string) $data[$field]));
            }
        }
        if ($request->has('enabled')) {
            $this->settings->set('novatel_enabled', (bool) $data['enabled']);
        }
        if ($request->has('sandbox')) {
            $this->settings->set('novatel_sandbox', (bool) $data['sandbox']);
        }

        $audit->log('بروزرسانی اتصال نواتل', 'تنظیمات', 'novatel', $request);

        return $this->ok(['settings' => $this->settings->publicState()]);
    }

    /** آزمون اتصال */
    public function test(): JsonResponse
    {
        $health = $this->client->health();

        AppSetting::query()->updateOrCreate(
            ['key' => 'novatel_last_test'],
            ['label' => 'آخرین آزمون اتصال نواتل', 'value' => now()->toDateTimeString(), 'category' => 'novatel']
        );

        return $this->ok($health);
    }

    /** همگام‌سازی فوری گزارش تماس‌ها */
    public function sync(Request $request): JsonResponse
    {
        $days = (int) $request->input('days', 1);
        $days = max(1, min(30, $days));

        try {
            $result = $this->sync->syncFromCdr($this->client, $days);
        } catch (NovatelException $e) {
            return $this->fail('novatel_error', $e->getMessage(), 422);
        }

        AppSetting::query()->updateOrCreate(
            ['key' => 'novatel_last_sync'],
            ['label' => 'آخرین همگام‌سازی نواتل', 'value' => now()->toDateTimeString(), 'category' => 'novatel']
        );

        return $this->ok($result + ['days' => $days]);
    }

    /** تماس کلیکی (Click to Dial) */
    public function dial(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'to' => ['required', 'string', 'max:20'],
            'from' => ['nullable', 'string', 'max:20'],
            'customer_id' => ['nullable', 'integer'],
        ]);

        $user = $request->user();
        $from = $data['from'] ?? ($user->mobile ?: $this->settings->adminPhone());
        if (! $from) {
            return $this->fail('novatel_missing_phone', 'برای تماس کلیکی، شمارهٔ کارشناس (یا شمارهٔ ادمین مرکز تلفن) لازم است.', 422);
        }
        if (! $this->client->isEnabled()) {
            return $this->fail('novatel_disabled', 'اتصال نواتل فعال نیست. ابتدا در صفحهٔ «اتصال به نواتل» آن را فعال کنید.', 422);
        }

        try {
            $result = $this->client->clickToDial($from, $data['to']);
        } catch (NovatelException $e) {
            return $this->fail('novatel_error', $e->getMessage(), 422);
        }

        $audit->log('تماس کلیکی نواتل', 'تماس', $data['to'], $request, ['from' => $from]);

        return $this->ok(['result' => $result, 'from' => $from, 'to' => $data['to']]);
    }

    /** دانلود فایل ضبط مکالمه از نواتل */
    public function recording(int $id)
    {
        $call = Call::findOrFail($id);
        $file = $call->recording_file ?: $call->recording_path;
        if (! $file) {
            abort(404, 'برای این تماس فایل ضبط ثبت نشده است.');
        }

        try {
            $binary = $this->client->downloadRecording($file);
        } catch (NovatelException $e) {
            abort(502, $e->getMessage());
        }

        $name = basename($file);
        if (! preg_match('/\.(mp3|wav|ogg)$/i', $name)) {
            $name .= '.mp3';
        }

        return response($binary, 200, [
            'Content-Type' => str_ends_with(strtolower($name), '.wav') ? 'audio/wav' : 'audio/mpeg',
            'Content-Disposition' => 'attachment; filename="'.$name.'"',
            'Cache-Control' => 'no-store',
        ]);
    }

    /** ارسال اطلاعات مشتری به CRM نواتل */
    public function pushCustomer(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $customer = Customer::findOrFail($id);
        $isCompany = $customer->type === 'merchant' && filled($customer->company);

        try {
            $result = $isCompany
                ? $this->client->createCompany([
                    'company_name' => $customer->company ?: $customer->name,
                    'phone_number' => $this->toIntl($customer->phone),
                    'company_national_id' => (string) ($customer->national_id ?? ''),
                    'address' => (string) ($customer->address ?? ''),
                    'email' => (string) ($customer->email ?? ''),
                    'name' => $customer->name,
                ])
                : $this->client->createPerson([
                    'name' => $customer->name,
                    'phone_number' => $this->toIntl($customer->phone),
                    'national_id' => (string) ($customer->national_id ?? ''),
                    'email' => (string) ($customer->email ?? ''),
                    'address' => (string) ($customer->address ?? ''),
                ]);
        } catch (NovatelException $e) {
            return $this->fail('novatel_error', $e->getMessage(), 422);
        }

        $externalId = $result['data']['ulid'] ?? null;
        if ($externalId) {
            $customer->forceFill(['external_crm_id' => $externalId])->save();
        }

        $audit->log('ارسال مشتری به نواتل', 'مشتری', $customer->code, $request, ['external_id' => $externalId]);

        return $this->ok(['external_id' => $externalId, 'mode' => $this->client->isSandbox() ? 'sandbox' : 'live']);
    }

    /* ================= کمکی ================= */

    private function toIntl(?string $phone): string
    {
        $digits = preg_replace('/\D/', '', (string) $phone) ?? '';
        if (str_starts_with($digits, '0')) {
            return '98'.substr($digits, 1);
        }

        return $digits;
    }

    private function localOperators(): array
    {
        return User::query()
            ->whereIn('role', ['agent', 'supervisor', 'qa'])
            ->orderBy('name')
            ->get()
            ->map(fn (User $u) => [
                'id' => $u->id,
                'name' => $u->name,
                'mobile' => $u->mobile,
                'role' => $u->role,
                'mapped' => filled($u->mobile),
            ])->all();
    }
}
