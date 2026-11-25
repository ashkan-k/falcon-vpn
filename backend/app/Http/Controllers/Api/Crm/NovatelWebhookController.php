<?php

namespace App\Http\Controllers\Api\Crm;

use App\Services\Novatel\CallSync;
use App\Services\Novatel\NovatelException;
use App\Services\Novatel\NovatelSettings;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;

/**
 * دریافت وب‌هوک‌های تماس نواتل (بدون احراز هویت کاربر، با کلید ApiKey).
 * مطابق مستند نواتل، سه وضعیت ringing / answer / hangup ارسال می‌شود.
 */
class NovatelWebhookController extends Controller
{
    use ApiResponse;

    public function __construct(
        private CallSync $sync,
        private NovatelSettings $settings,
    ) {}

    public function voip(Request $request, string $event): JsonResponse
    {
        $expected = $this->settings->apiKey();
        $provided = (string) ($request->header('ApiKey') ?? $request->header('api-key') ?? $request->input('ApiKey', ''));

        // اگر کلید تنظیم نشده باشد، وب‌هوک پذیرفته نمی‌شود (جلوگیری از ثبت تماس جعلی)
        if ($expected === '') {
            return $this->fail('novatel_not_configured', 'کلید وب‌هوک نواتل تنظیم نشده است؛ ابتدا در صفحهٔ «اتصال به نواتل» آن را ثبت کنید.', 503);
        }

        if (! hash_equals($expected, $provided)) {
            return $this->fail('unauthorized', 'کلید وب‌هوک معتبر نیست.', 401);
        }

        if (! in_array($event, ['ringing', 'answer', 'endcall', 'hangup'], true)) {
            return $this->fail('invalid_event', 'نوع رویداد پشتیبانی نمی‌شود.', 422);
        }

        $payload = $request->all();
        if ($payload === []) {
            return $this->fail('empty_payload', 'بدنهٔ وب‌هوک خالی است.', 422);
        }

        try {
            $call = $this->sync->handleEvent($event === 'hangup' ? 'endcall' : $event, $payload);
        } catch (NovatelException $e) {
            Log::warning('novatel webhook rejected', ['event' => $event, 'message' => $e->getMessage()]);

            return $this->fail('novatel_webhook', $e->getMessage(), 422);
        }

        return $this->ok([
            'call_id' => $call->call_id,
            'provider_id' => $call->provider_id,
            'status' => $call->status,
            'customer_linked' => (bool) $call->customer_id,
            'recording' => (bool) $call->recording_file,
        ]);
    }
}
