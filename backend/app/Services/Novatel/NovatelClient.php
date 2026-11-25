<?php

namespace App\Services\Novatel;

use App\Models\AppSetting;
use Illuminate\Http\Client\PendingRequest;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

/**
 * کلاینت نواتل — پوشش APIهای CCaaS نسخهٔ ۲.۴.۲ و CRM نسخهٔ ۲.۲
 *
 * همهٔ مسیرها بر اساس مستندات رسمی نواتل پیاده‌سازی شده‌اند:
 *  - CDR: cdrLogs / cdrLogCount / cdrFullLogs / operator stats / missed calls
 *  - IPBX: click2dial / download / voice-mail / nnava-number
 *  - CRM: people / companies / lead / ticket / experts
 *
 * اگر توکن تنظیم نشده باشد و «حالت آزمایشی» روشن باشد، پاسخ نمونه برگردانده می‌شود
 * تا کل جریان (وب‌هوک، همگام‌سازی، تماس کلیکی، دانلود ضبط) قابل آزمون باشد.
 */
class NovatelClient
{
    public function __construct(private ?NovatelSettings $settings = null)
    {
        $this->settings ??= new NovatelSettings();
    }

    /* ================= وضعیت ================= */

    public function isConfigured(): bool
    {
        return $this->settings->token() !== '';
    }

    public function isEnabled(): bool
    {
        return $this->settings->enabled() && ($this->isConfigured() || $this->settings->sandbox());
    }

    public function isSandbox(): bool
    {
        return ! $this->isConfigured() && $this->settings->sandbox();
    }

    /** آزمون اتصال: دریافت لیست اپراتورها */
    public function health(): array
    {
        $started = microtime(true);
        try {
            $list = $this->operators();
            $count = is_array($list) ? count($list) : 0;

            return [
                'ok' => true,
                'mode' => $this->isSandbox() ? 'sandbox' : 'live',
                'operators' => $count,
                'latency_ms' => (int) round((microtime(true) - $started) * 1000),
                'message' => $this->isSandbox()
                    ? 'حالت آزمایشی فعال است؛ پاسخ نمونه برگشت. برای اتصال واقعی توکن نواتل را وارد کنید.'
                    : 'اتصال به نواتل برقرار شد.',
            ];
        } catch (NovatelException $e) {
            return [
                'ok' => false,
                'mode' => $this->isSandbox() ? 'sandbox' : 'live',
                'operators' => 0,
                'latency_ms' => (int) round((microtime(true) - $started) * 1000),
                'message' => $e->getMessage(),
            ];
        }
    }

    /* ================= CDR (گزارش تماس‌ها) ================= */

    /** گزارش رکورد مکالمات — POST /cdr/api/v2/cdr/cdrLogs/{tenant}/{offset} */
    public function cdrLogs(array $filters = [], int $offset = 0): array
    {
        $payload = $this->cdrPayload($filters);

        if ($this->isSandbox()) {
            return $this->sandboxCdr($payload, $offset);
        }

        $url = sprintf('%s/v2/cdr/cdrLogs/%s/%d', $this->base('cdr'), urlencode($this->settings->tenant()), $offset);

        return $this->post($url, $payload, 'دریافت گزارش تماس‌ها');
    }

    /** تعداد رکوردهای گزارش — POST /cdr/api/v1/cdr/cdrLogCount/{tenant} */
    public function cdrLogCount(array $filters = []): array
    {
        if ($this->isSandbox()) {
            return ['count' => count($this->sandboxCdr($this->cdrPayload($filters), 0))];
        }

        $url = sprintf('%s/v1/cdr/cdrLogCount/%s', $this->base('cdr'), urlencode($this->settings->tenant()));

        return $this->post($url, $this->cdrPayload($filters, false), 'دریافت تعداد رکورد تماس‌ها');
    }

    /** گزارش پیشرفته — POST /cdr/api/v2/cdr/cdrFullLogs/{tenant}/{offset} */
    public function cdrFullLogs(array $filters = [], int $offset = 0): array
    {
        if ($this->isSandbox()) {
            return $this->sandboxCdr($this->cdrPayload($filters), $offset);
        }

        $url = sprintf('%s/v2/cdr/cdrFullLogs/%s/%d', $this->base('cdr'), urlencode($this->settings->tenant()), $offset);

        return $this->post($url, $this->cdrPayload($filters), 'دریافت گزارش پیشرفتهٔ تماس‌ها');
    }

    /** عملکرد اپراتورها — POST /cdr/api/v1/cdr/operator/stats */
    public function operatorStats(array $filters = []): array
    {
        if ($this->isSandbox()) {
            return [
                ['operator' => '989120000001', 'name' => 'کارشناس نمونه', 'answered' => 42, 'missed' => 3, 'avg_talk' => 184],
            ];
        }

        return $this->post($this->base('cdr').'/v1/cdr/operator/stats', $this->cdrPayload($filters, false), 'دریافت عملکرد اپراتورها');
    }

    /** تماس‌های از دست رفته — POST /cdr/api/v1/cdr/canceled/noanswer/cumulative/{offset} */
    public function missedCalls(array $filters = [], int $offset = 0): array
    {
        if ($this->isSandbox()) {
            return ['TotalCount' => [['Count' => 0]], 'Data' => []];
        }

        $url = sprintf('%s/v1/cdr/canceled/noanswer/cumulative/%d', $this->base('cdr'), $offset);

        return $this->post($url, $this->cdrPayload($filters), 'دریافت تماس‌های از دست رفته');
    }

    /* ================= IPBX ================= */

    /** تماس کلیکی — POST /ipbx/api/v1/click2dial/dial */
    public function clickToDial(string $from, string $to, ?string $admin = null): array
    {
        $payload = [
            'from' => $from,
            'to' => $to,
            'admin' => $admin ?? $this->settings->adminPhone(),
        ];

        if ($this->isSandbox()) {
            return ['status' => 200, 'message' => 'تماس آزمایشی ایجاد شد (حالت شبیه‌سازی)', 'sandbox' => true, 'payload' => $payload];
        }

        return $this->post($this->base('ipbx').'/v1/click2dial/dial', $payload, 'برقراری تماس کلیکی');
    }

    /** دانلود فایل ضبط‌شده — GET /ipbx/api/v1/download/{file} */
    public function downloadRecording(string $file): string
    {
        if ($this->isSandbox()) {
            // یک فایل صوتی کوتاه و معتبر (WAV سکوت) تا جریان دانلود قابل آزمون باشد
            return $this->silentWav();
        }

        $file = basename($file);
        $response = $this->request()->get($this->base('ipbx').'/v1/download/'.rawurlencode($file));

        if (! $response->successful()) {
            throw new NovatelException('دانلود فایل ضبط مکالمه ناموفق بود (کد '.$response->status().').');
        }

        return $response->body();
    }

    /** لیست صندوق‌های صوتی — GET /ipbx/api/v1/voice-mail */
    public function voicemails(): array
    {
        if ($this->isSandbox()) {
            return [[
                'voicemail_uuid' => 'sandbox-voicemail-0001',
                'voicemail_id' => '14000',
                'voicemail_enabled' => 'true',
                'voicemail_mail_to' => 'callcenter@finopal.ir',
            ]];
        }

        return $this->get($this->base('ipbx').'/v1/voice-mail', 'دریافت لیست صندوق‌های صوتی');
    }

    /** پیام‌های یک صندوق — GET /ipbx/api/v1/voice-mail/{uuid}/message */
    public function voicemailMessages(string $uuid): array
    {
        if ($this->isSandbox()) {
            return [];
        }

        return $this->get($this->base('ipbx').'/v1/voice-mail/'.rawurlencode($uuid).'/message', 'دریافت پیام‌های صندوق صوتی');
    }

    /** لیست اپراتورها/کارشناسان — GET /ipbx/api/v1/nnava-number */
    public function operators(): array
    {
        if ($this->isSandbox()) {
            return [
                ['number' => '989120000001', 'name' => 'سارا', 'family' => 'محمدی', 'uuid' => 'sbx-1', 'role' => 'agent', 'numberType' => 'navatel'],
                ['number' => '989120000002', 'name' => 'امیر', 'family' => 'احمدی', 'uuid' => 'sbx-2', 'role' => 'agent', 'numberType' => 'navatel'],
            ];
        }

        return $this->get($this->base('ipbx').'/v1/nnava-number', 'دریافت لیست اپراتورها');
    }

    /* ================= CRM API نواتل ================= */

    /** ذخیرهٔ شخص — POST /ci-biz/api/v1/people/create */
    public function createPerson(array $data): array
    {
        if ($this->isSandbox()) {
            return ['data' => ['ulid' => 'sbx-person-'.substr(md5(json_encode($data)), 0, 10)], 'message' => 'ذخیره شد (شبیه‌سازی)', 'status' => 200];
        }

        return $this->post($this->base('people').'/people/create', $data, 'ثبت مخاطب در نواتل');
    }

    /** ذخیرهٔ شرکت — POST /ci-biz/api/v1/companies/create */
    public function createCompany(array $data): array
    {
        if ($this->isSandbox()) {
            return ['data' => ['ulid' => 'sbx-company-'.substr(md5(json_encode($data)), 0, 10)], 'message' => 'ذخیره شد (شبیه‌سازی)', 'status' => 200];
        }

        return $this->post($this->base('people').'/companies/create', $data, 'ثبت شرکت در نواتل');
    }

    /** ثبت لید — POST /lead/api/v1/add */
    public function createLead(array $data): array
    {
        if ($this->isSandbox()) {
            return ['data' => ['lead_id' => 'sbx-lead-'.substr(md5(json_encode($data)), 0, 10), 'tracking_code' => '4840295355'], 'message' => '', 'status' => 200];
        }

        return $this->post($this->base('lead').'/add', $data, 'ثبت لید در نواتل');
    }

    /** ثبت تیکت — POST /ticket/api/v1/create */
    public function createTicket(array $data): array
    {
        if ($this->isSandbox()) {
            return ['data' => ['ulid' => 'sbx-ticket-'.substr(md5(json_encode($data)), 0, 10)], 'message' => '', 'status' => 200];
        }

        return $this->post($this->base('ticket').'/create', $data, 'ثبت تیکت در نواتل');
    }

    /* ================= لایهٔ HTTP ================= */

    private function request(): PendingRequest
    {
        return Http::withHeaders([
            'Authorization' => $this->settings->token(),
            'Content-Type' => 'application/json',
            'Accept' => 'application/json',
        ])->timeout(config('novatel.timeout', 20));
    }

    private function post(string $url, array $payload, string $label): array
    {
        try {
            $response = $this->request()->post($url, $payload);
        } catch (\Throwable $e) {
            Log::warning('novatel request failed', ['url' => $url, 'message' => $e->getMessage()]);

            throw new NovatelException("{$label} ناموفق بود: ارتباط با سرور نواتل برقرار نشد.");
        }

        return $this->decode($response, $label);
    }

    private function get(string $url, string $label): array
    {
        try {
            $response = $this->request()->get($url);
        } catch (\Throwable $e) {
            Log::warning('novatel request failed', ['url' => $url, 'message' => $e->getMessage()]);

            throw new NovatelException("{$label} ناموفق بود: ارتباط با سرور نواتل برقرار نشد.");
        }

        return $this->decode($response, $label);
    }

    private function decode($response, string $label): array
    {
        if (! $response->successful()) {
            throw new NovatelException("{$label} ناموفق بود (کد {$response->status()}) — توکن و دسترسی نواتل را بررسی کنید.");
        }

        $json = $response->json();
        if (! is_array($json)) {
            throw new NovatelException("پاسخ نواتل برای «{$label}» قابل خواندن نبود.");
        }

        // کدهای خطای مستند نواتل: ۱۰۰۰ شناسه نامعتبر، ۲۰۰۱ اتمام توکن، ۲۰۰۲ اکانت نامعتبر
        $code = (int) ($json['code'] ?? $json['status'] ?? 200);
        if (in_array($code, [1000, 2001, 2002, 500], true) || (isset($json['status']) && (int) $json['status'] >= 400)) {
            $msg = $json['message'] ?? 'خطای نواتل';

            throw new NovatelException("{$label} ناموفق بود: {$msg}");
        }

        return $json;
    }

    private function base(string $key): string
    {
        return rtrim((string) config("novatel.base.$key"), '/');
    }

    private function cdrPayload(array $filters, bool $withLimit = true): array
    {
        $payload = [
            'destination' => $filters['destination'] ?? '',
            'caller' => $filters['caller'] ?? '',
            'queueID' => $filters['queueID'] ?? '',
            'from_date' => $filters['from_date'] ?? now()->subDays(1)->format('Y-m-d H:i:s'),
            'to_date' => $filters['to_date'] ?? now()->format('Y-m-d H:i:s'),
            'call_type' => $filters['call_type'] ?? '',
        ];

        if ($withLimit) {
            $payload['limit'] = (int) ($filters['limit'] ?? 50);
        }

        return $payload;
    }

    /* ================= دادهٔ آزمایشی ================= */

    private function sandboxCdr(array $payload, int $offset): array
    {
        $rows = [];
        for ($i = 0; $i < 3; $i++) {
            $n = $offset + $i;
            $start = now()->subMinutes(25 * ($n + 1));
            $rows[] = [
                'id' => ['x_cid' => 'sbx-'.date('Ymd').'-'.$n],
                'caller' => '98912'.str_pad((string) (1000000 + $n), 7, '0', STR_PAD_LEFT),
                'destination' => '9821912000000',
                'direction' => $n % 2 === 0 ? 'in' : 'out',
                'call_type' => 'in',
                'queueName' => 'پشتیبانی',
                'didNumber' => '912000000',
                'started_at' => $start->format('Y-m-d H:i:s'),
                'setup_time' => $start->timestamp,
                'answered_at' => $start->copy()->addSeconds(12)->format('Y-m-d H:i:s'),
                'end_time' => $start->copy()->addSeconds(96)->format('Y-m-d H:i:s'),
                'duration' => 84,
                'buildSeconds' => 12,
                'state' => $n === 2 ? 'unanswered' : 'answered',
                'disconnectionCause' => $n === 2 ? ['NO_ANSWER'] : ['NORMAL_UNSPECIFIED'],
                'rec_file' => $n === 2 ? '' : 'sbx-rec-'.$n.'.mp3',
                'agent' => '98912000000'.($i + 1),
            ];
        }

        return $rows;
    }

    private function silentWav(): string
    {
        $sampleRate = 8000;
        $seconds = 1;
        $data = str_repeat("\x00", $sampleRate * $seconds);
        $subchunk2 = strlen($data);

        return 'RIFF'.pack('V', 36 + $subchunk2).'WAVEfmt '.pack('V', 16).pack('v', 1).pack('v', 1)
            .pack('V', $sampleRate).pack('V', $sampleRate).pack('v', 1).pack('v', 8)
            .'data'.pack('V', $subchunk2).$data;
    }
}
