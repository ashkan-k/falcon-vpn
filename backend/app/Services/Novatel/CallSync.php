<?php

namespace App\Services\Novatel;

use App\Models\Call;
use App\Models\Customer;
use App\Models\User;
use Illuminate\Support\Carbon;
use Illuminate\Support\Facades\Log;

/**
 * پردازش رویدادهای تماس نواتل (وب‌هوک) و همگام‌سازی گزارش CDR.
 *
 * مسیر وب‌هوک بر اساس مستند نواتل:
 *   ringing : POST {YOUR_URL}/api/navatel/Voip/Call
 *   answer  : POST {YOUR_URL}/api/navatel/Voip/Answer
 *   hangup  : POST {YOUR_URL}/api/navatel/Voip/Endcall
 * در این سامانه یک مسیر یکپارچه استفاده می‌شود:
 *   POST /api/v1/webhooks/novatel/voip/{ringing|answer|endcall}
 */
class CallSync
{
    /** ثبت رویداد وب‌هوک */
    public function handleEvent(string $event, array $payload): Call
    {
        $providerId = (string) ($payload['callID'] ?? $payload['callId'] ?? $payload['id'] ?? '');
        if ($providerId === '') {
            throw new NovatelException('شناسهٔ تماس (callID) در بدنهٔ وب‌هوک وجود ندارد.');
        }

        $call = Call::query()->where('provider_id', $providerId)->first();
        $source = $this->normalizePhone((string) ($payload['source'] ?? $payload['caller'] ?? ''));
        $destination = $this->normalizePhone((string) ($payload['destination'] ?? ''));
        $direction = strtolower((string) ($payload['direction'] ?? 'in')) === 'out' ? 'outbound' : 'inbound';
        $phone = $direction === 'inbound' ? $source : $destination;
        $state = strtolower((string) ($payload['state'] ?? ''));
        $eventTime = $this->parseTime($payload['eventTime'] ?? null) ?? now();

        if (! $call) {
            $call = new Call();
            $call->provider_id = $providerId;
            $call->call_id = $this->nextCallCode();
            $call->phone = $phone ?: '—';
            $call->direction = $direction;
            $call->started_at = $eventTime;
            $call->status = 'missed';
            $call->recording_until = $eventTime->copy()->addYear();
        }

        $call->provider_linked_id = $payload['linkedId'] ?? $call->provider_linked_id;

        // اتصال به مشتری و کارشناس بر اساس شماره
        $customer = Customer::query()->where('phone', $phone)->first();
        if ($customer) {
            $call->customer_id = $customer->id;
        }
        if ($agentPhone = $this->normalizePhone((string) ($payload['agent'] ?? ''))) {
            $agent = User::query()->where('mobile', $agentPhone)->first();
            if ($agent) {
                $call->agent_id = $agent->id;
            }
        }

        if ($event === 'answer' || $state === 'answered') {
            $call->answered_at = $eventTime;
            $call->status = 'answered';
            $call->provider_state = 'answered';
        }

        if ($event === 'hangup' || $event === 'endcall' || isset($payload['endtime'])) {
            $call->ended_at = $this->parseTime($payload['endtime'] ?? $payload['endTime'] ?? null) ?? now();
            $call->duration_sec = (int) ($payload['duration'] ?? 0);
            $call->wait_sec = (int) ($payload['buildSeconds'] ?? 0);
            $call->status = ($state === 'unanswered' || $state === '') ? ($call->answered_at ? 'answered' : 'missed') : ($state === 'answered' ? 'answered' : 'missed');
            $call->provider_state = $state ?: $call->status;

            if (! empty($payload['rec_file'])) {
                $call->recording_file = (string) $payload['rec_file'];
                $call->recording_path = (string) $payload['rec_file'];
                $call->recording_until = ($call->started_at ?? $eventTime)->copy()->addYear();
            }
        }

        $call->save();

        return $call;
    }

    /**
     * همگام‌سازی گزارش CDR برای بازهٔ مشخص.
     *
     * @return array{created:int, updated:int, skipped:int, error:?string}
     */
    public function syncFromCdr(NovatelClient $client, int $days = 1): array
    {
        $created = 0;
        $updated = 0;
        $skipped = 0;

        $from = now()->subDays(max(1, $days))->startOfDay();
        $to = now();

        $offset = 0;
        $limit = 50;

        while ($offset < 500) {
            $rows = $client->cdrLogs([
                'from_date' => $from->format('Y-m-d H:i:s'),
                'to_date' => $to->format('Y-m-d H:i:s'),
                'limit' => $limit,
            ], $offset);

            // پاسخ ممکن است آرایهٔ ساده یا {Data: [...]} باشد
            $items = $rows['Data'] ?? $rows['data'] ?? $rows;
            if (! is_array($items) || $items === []) {
                break;
            }

            foreach ($items as $row) {
                if (! is_array($row)) {
                    $skipped++;

                    continue;
                }
                $providerId = (string) ($row['id']['x_cid'] ?? $row['callID'] ?? $row['id'] ?? '');
                if ($providerId === '') {
                    $skipped++;

                    continue;
                }

                $call = Call::query()->where('provider_id', $providerId)->first();
                $isNew = ! $call;
                $call ??= new Call();

                $direction = in_array(($row['direction'] ?? 'in'), ['out', 'outbound'], true) ? 'outbound' : 'inbound';
                $caller = $this->normalizePhone((string) ($row['caller'] ?? ''));
                $destination = $this->normalizePhone((string) ($row['destination'] ?? ''));
                $phone = $direction === 'inbound' ? $caller : ($destination ?: $caller);

                $started = $this->parseTime($row['started_at'] ?? null)
                    ?? (isset($row['setup_time']) ? Carbon::createFromTimestamp((int) $row['setup_time']) : now());

                $call->provider_id = $providerId;
                $call->call_id = $call->call_id ?: $this->nextCallCode();
                $call->phone = $phone ?: $call->phone;
                $call->direction = $direction;
                $call->started_at = $started;
                $call->duration_sec = (int) ($row['duration'] ?? $call->duration_sec ?? 0);
                $call->wait_sec = (int) ($row['buildSeconds'] ?? $call->wait_sec ?? 0);
                $call->queue_name = $row['queueName'] ?? $call->queue_name;
                $call->provider_state = $row['state'] ?? $call->provider_state;

                $causes = $row['disconnectionCause'] ?? [];
                $cause = is_array($causes) ? (string) ($causes[0] ?? '') : (string) $causes;
                $call->status = match (true) {
                    ! empty($row['rec_file']) => 'answered',
                    $cause === 'NO_ANSWER', $cause === 'RECOVERY_ON_TIMER_EXPIRE' => 'missed',
                    $cause === 'ORIGINATOR_CANCEL' => 'abandoned',
                    $cause === 'CALL_REJECTED' => 'busy',
                    ($row['state'] ?? '') === 'answered' => 'answered',
                    default => $call->status ?: 'missed',
                };

                if (! empty($row['rec_file'])) {
                    $call->recording_file = (string) $row['rec_file'];
                    $call->recording_path = (string) $row['rec_file'];
                    $call->recording_until = $started->copy()->addYear();
                }

                if ($customer = Customer::query()->where('phone', $phone)->first()) {
                    $call->customer_id = $customer->id;
                }

                $call->save();
                $isNew ? $created++ : $updated++;
            }

            if (count($items) < $limit) {
                break;
            }
            $offset += $limit;
        }

        return ['created' => $created, 'updated' => $updated, 'skipped' => $skipped, 'error' => null];
    }

    /* ================= کمکی ================= */

    public function normalizePhone(string $phone): string
    {
        $digits = preg_replace('/\D/', '', $phone) ?? '';
        if ($digits === '') {
            return '';
        }
        if (str_starts_with($digits, '0098')) {
            $digits = '0'.substr($digits, 4);
        } elseif (str_starts_with($digits, '98') && strlen($digits) === 12) {
            $digits = '0'.substr($digits, 2);
        }

        return $digits;
    }

    private function parseTime(mixed $value): ?Carbon
    {
        if ($value === null || $value === '') {
            return null;
        }
        if (is_numeric($value)) {
            return Carbon::createFromTimestamp((int) $value);
        }

        try {
            return Carbon::parse((string) $value);
        } catch (\Throwable) {
            return null;
        }
    }

    private function nextCallCode(): string
    {
        $last = Call::query()->orderByDesc('id')->value('call_id');
        $num = 90210;
        if (is_string($last) && preg_match('/(\d+)/', $last, $m)) {
            $num = (int) $m[1] + 1;
        }

        do {
            $code = 'CALL-'.$num;
            $num++;
        } while (Call::query()->where('call_id', $code)->exists());

        return $code;
    }
}
