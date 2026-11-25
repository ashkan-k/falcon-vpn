<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\SatisfactionSurvey;
use App\Services\Audit\AuditLogger;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class SurveyController extends Controller
{
    use ApiResponse;

    public function index(Request $request): JsonResponse
    {
        $q = SatisfactionSurvey::query()->with(['customer:id,code,name', 'call:id,call_id', 'agent:id,name']);

        if ($score = $request->input('score')) {
            $q->where('score', $score);
        }
        if ($level = $request->input('level')) {
            $q->where('level', $level);
        }
        if ($agent = $request->input('agent_id')) {
            $q->where('agent_id', $agent);
        }
        if ($status = $request->input('followup_status')) {
            $q->where('followup_status', $status);
        }
        if ($from = $request->input('from')) {
            $q->whereDate('created_at', '>=', $from);
        }
        if ($to = $request->input('to')) {
            $q->whereDate('created_at', '<=', $to);
        }

        $perPage = min(max((int) $request->input('per_page', 20), 1), 100);
        $paginator = $q->latest()->paginate($perPage);

        $all = (clone $q)->get();
        $counts = $all->countBy('score');

        return $this->ok([
            'items' => $paginator->items(),
            'total' => $paginator->total(),
            'summary' => [
                'average' => round((float) ($all->avg('score') ?? 0), 2),
                'count' => $all->count(),
                'distribution' => collect(range(1, 5))->mapWithKeys(fn ($s) => [$s => $counts->get($s, 0)]),
                'needs_followup' => $all->whereIn('followup_status', ['open', 'in_progress'])->count(),
                'by_agent' => $all->whereNotNull('agent_name')->groupBy('agent_name')->map(fn ($rows) => [
                    'name' => $rows->first()->agent_name,
                    'count' => $rows->count(),
                    'average' => round((float) $rows->avg('score'), 2),
                ])->values(),
            ],
        ]);
    }

    public function store(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'call_id' => ['nullable', 'exists:calls,id'],
            'request_id' => ['nullable', 'exists:requests,id'],
            'customer_id' => ['nullable', 'exists:customers,id'],
            'agent_id' => ['nullable', 'exists:users,id'],
            'score' => ['required', 'integer', 'min:1', 'max:5'],
            'comment' => ['nullable', 'string', 'max:1000'],
        ]);

        $call = ! empty($data['call_id']) ? \App\Models\Call::find($data['call_id']) : null;
        $req = ! empty($data['request_id']) ? \App\Models\CrmRequest::find($data['request_id']) : null;
        $agent = ! empty($data['agent_id']) ? \App\Models\User::find($data['agent_id']) : null;

        $data['level'] = SatisfactionSurvey::levelFor((int) $data['score']);
        // کارشناس از تماس، درخواست یا کاربر انتخاب‌شده تشخیص داده می‌شود تا سنجش رضایت همیشه به یک کارشناس منتسب باشد (بند ۵-۳-۱)
        $data['agent_name'] ??= $call?->agent_name ?? $req?->assignee_name ?? $agent?->name;
        $data['customer_id'] ??= $call?->customer_id ?? $req?->customer_id;
        $data['followup_status'] = (int) $data['score'] >= 4 ? 'not_needed' : 'open';

        $survey = SatisfactionSurvey::create($data);
        if ($call) {
            $call->update(['csat_score' => $survey->score]);
        }
        $audit->log('ثبت نظرسنجی', 'نظرسنجی', (string) $survey->id, $request);

        return $this->ok($survey, 201);
    }

    public function followup(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'followup_status' => ['required', 'string', 'max:20'],
            'followup_note' => ['nullable', 'string', 'max:1000'],
        ]);

        $survey = SatisfactionSurvey::findOrFail($id);
        $survey->update($data);
        $audit->log('پیگیری نارضایتی', 'نظرسنجی', (string) $survey->id, $request, $data);

        return $this->ok($survey);
    }
}
