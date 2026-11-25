<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\Call;
use App\Models\Complaint;
use App\Models\CrmRequest;
use App\Models\SatisfactionSurvey;
use App\Support\Fa;
use App\Support\Jalali;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\StreamedResponse;

class ReportController extends Controller
{
    use ApiResponse;

    /**
     * گزارشگیری تفکیکی بر حسب سال / ماه / هفته / روز / ساعت
     * بند ۱-۵-۱-۶ و ۶-۴ الزامات شاپرک
     */
    public function series(Request $request): JsonResponse
    {
        $range = $request->input('range', '30d');
        $groupBy = $request->input('group_by', 'day');
        $type = $request->input('type', 'all');

        $buckets = $this->buckets($range, $groupBy);

        $requests = CrmRequest::query()->whereBetween('created_at', [$buckets['from'], $buckets['to']])->get();
        if ($type !== 'all') {
            $requests = $requests->where('type', $type);
        }
        $calls = Call::query()->whereBetween('started_at', [$buckets['from'], $buckets['to']])->get();
        $complaints = Complaint::query()->whereBetween('created_at', [$buckets['from'], $buckets['to']])->get();
        $surveys = SatisfactionSurvey::query()->whereBetween('created_at', [$buckets['from'], $buckets['to']])->get();

        $series = array_map(function ($bucket) use ($requests, $calls, $complaints, $surveys, $groupBy) {
            $inBucket = fn ($item, $field) => $this->bucketKey($item->{$field}, $groupBy) === $bucket['key'];
            $req = $requests->filter(fn ($r) => $inBucket($r, 'created_at'));
            $cl = $calls->filter(fn ($c) => $inBucket($c, 'started_at'));
            $cp = $complaints->filter(fn ($c) => $inBucket($c, 'created_at'));
            $sv = $surveys->filter(fn ($s) => $inBucket($s, 'created_at'));

            return [
                'key' => $bucket['key'],
                'label' => $bucket['label'],
                'requests' => $req->count(),
                'calls' => $cl->count(),
                'answered' => $cl->where('status', 'answered')->count(),
                'complaints' => $cp->count(),
                'sla_breached' => $req->where('sla_state', 'breached')->count(),
                'csat' => $sv->isNotEmpty() ? round((float) $sv->avg('score'), 2) : 0,
                'avg_response_min' => $req->whereNotNull('first_response_at')->isNotEmpty()
                    ? round((float) $req->whereNotNull('first_response_at')->avg(fn ($r) => $r->created_at->diffInMinutes($r->first_response_at)), 1)
                    : 0,
            ];
        }, $buckets['items']);

        return $this->ok([
            'group_by' => $groupBy,
            'range' => $range,
            'series' => $series,
        ]);
    }

    public function summary(Request $request): JsonResponse
    {
        $requests = CrmRequest::query()->get();
        $calls = Call::query()->get();
        $complaints = Complaint::query()->get();
        $surveys = SatisfactionSurvey::query()->get();

        return $this->ok([
            'total_requests' => $requests->count(),
            'total_calls' => $calls->count(),
            'total_complaints' => $complaints->count(),
            'answered_rate' => $calls->isNotEmpty() ? round($calls->where('status', 'answered')->count() / $calls->count() * 100, 1) : 0,
            'avg_response' => round((float) ($requests->whereNotNull('first_response_at')->avg(fn ($r) => $r->created_at->diffInMinutes($r->first_response_at)) ?? 0), 1),
            'avg_resolution_hours' => round((float) ($requests->whereNotNull('resolved_at')->avg(fn ($r) => $r->created_at->diffInHours($r->resolved_at)) ?? 0), 1),
            'csat' => round((float) ($surveys->avg('score') ?? 0), 2),
            'sla_compliance' => $requests->isNotEmpty() ? round($requests->where('sla_state', 'on_time')->count() / $requests->count() * 100, 1) : 0,
            'escalated' => $requests->where('escalated', true)->count(),
        ]);
    }

    /**
     * خروجی CSV — بند ۱-۵-۱-۶ و ۶-۴
     */
    public function export(Request $request): StreamedResponse
    {
        $q = CrmRequest::query()->with('customer:id,name,code');

        if ($from = $request->input('from')) {
            $q->whereDate('created_at', '>=', $from);
        }
        if ($to = $request->input('to')) {
            $q->whereDate('created_at', '<=', $to);
        }
        if ($status = $request->input('status')) {
            $q->where('status', $status);
        }

        $rows = $q->latest()->limit(5000)->get();

        return response()->streamDownload(function () use ($rows) {
            $handle = fopen('php://output', 'w');
            fwrite($handle, "\xEF\xBB\xBF");
            // عنوان ستون‌ها و مقادیر همه فارسی هستند؛ تاریخ هم شمسی و به ترتیب تاریخ-ساعت
            fputcsv($handle, ['کد', 'مشتری', 'نوع', 'موضوع', 'وضعیت', 'اولویت', 'کانال', 'کارشناس', 'تاریخ ایجاد', 'وضعیت SLA']);
            foreach ($rows as $r) {
                fputcsv($handle, [
                    Jalali::faDigits((string) $r->code),
                    $r->customer_name,
                    Fa::of(Fa::REQUEST_TYPE, $r->type),
                    $r->subject,
                    Fa::requestStatus($r->status),
                    Fa::of(Fa::PRIORITY, $r->priority),
                    Fa::of(Fa::CHANNEL, $r->channel),
                    $r->assignee_name,
                    Jalali::dateTime($r->created_at),
                    Fa::of(Fa::SLA_STATE, $r->sla_state),
                ]);
            }
            fclose($handle);
        }, $this->exportFileName(), [
            'Content-Type' => 'text/csv; charset=UTF-8',
        ]);
    }

    /** نام فایل خروجی با تاریخ شمسی */
    private function exportFileName(): string
    {
        [$y, $m, $d] = Jalali::toJalali((int) now()->year, (int) now()->month, (int) now()->day);

        return sprintf('crm-report-%04d-%02d-%02d.csv', $y, $m, $d);
    }

    private function buckets(string $range, string $groupBy): array
    {
        $now = now();
        $from = match ($range) {
            '24h' => $now->copy()->subDay(),
            '7d' => $now->copy()->subDays(7),
            '14d' => $now->copy()->subDays(14),
            '90d' => $now->copy()->subDays(90),
            '1y' => $now->copy()->subYear(),
            default => $now->copy()->subDays(30),
        };

        $items = [];
        if ($groupBy === 'hour') {
            for ($h = 23; $h >= 0; $h--) {
                $items[] = ['key' => str_pad((string) $h, 2, '0', STR_PAD_LEFT), 'label' => str_pad((string) $h, 2, '0', STR_PAD_LEFT).':00'];
            }
            $from = $now->copy()->subDay()->startOfDay();
        } elseif ($groupBy === 'day') {
            $days = match ($range) { '7d' => 7, '14d' => 14, '90d' => 14, '1y' => 30, default => 14 };
            for ($d = $days - 1; $d >= 0; $d--) {
                $date = $now->copy()->subDays($d);
                $items[] = ['key' => $date->toDateString(), 'label' => Jalali::short($date)];
            }
            $from = $now->copy()->subDays($days)->startOfDay();
        } elseif ($groupBy === 'week') {
            for ($w = 7; $w >= 0; $w--) {
                $date = $now->copy()->subWeeks($w)->startOfWeek();
                $items[] = ['key' => $date->format('o-W'), 'label' => 'هفتهٔ '.Jalali::short($date)];
            }
            $from = $now->copy()->subWeeks(8)->startOfWeek();
        } elseif ($groupBy === 'month') {
            for ($m = 11; $m >= 0; $m--) {
                $date = $now->copy()->subMonths($m)->startOfMonth();
                $items[] = ['key' => $date->format('Y-m'), 'label' => Jalali::monthLabel($date)];
            }
            $from = $now->copy()->subYear()->startOfMonth();
        } else {
            for ($y = 5; $y >= 0; $y--) {
                $date = $now->copy()->subYears($y);
                $items[] = ['key' => (string) $date->year, 'label' => Jalali::year($date)];
            }
            $from = $now->copy()->subYears(6)->startOfYear();
        }

        return ['items' => $items, 'from' => $from, 'to' => $now];
    }

    private function bucketKey($date, string $groupBy): string
    {
        if (! $date) {
            return '';
        }

        return match ($groupBy) {
            'hour' => $date->format('H'),
            'day' => $date->toDateString(),
            'week' => $date->format('o-W'),
            'month' => $date->format('Y-m'),
            default => (string) $date->year,
        };
    }
}
