<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\CrmRequest;
use App\Models\Customer;
use App\Models\RequestHistory;
use App\Models\RequestMessage;
use App\Services\Audit\AuditLogger;
use App\Support\Fa;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class RequestController extends Controller
{
    use ApiResponse;

    public function index(Request $request): JsonResponse
    {
        $q = CrmRequest::query()->with(['customer:id,code,name', 'assignee:id,name']);

        if ($search = trim((string) $request->input('q', ''))) {
            $q->where(function ($inner) use ($search) {
                $inner->where('code', 'like', "%{$search}%")
                    ->orWhere('subject', 'like', "%{$search}%")
                    ->orWhereHas('customer', fn ($c) => $c->where('name', 'like', "%{$search}%"));
            });
        }
        foreach (['status', 'type', 'priority', 'channel', 'sla_state'] as $field) {
            if ($value = $request->input($field)) {
                $q->where($field, $value);
            }
        }
        if ($assignee = $request->input('assignee_id')) {
            $q->where('assignee_id', $assignee);
        }
        if ($customer = $request->input('customer_id')) {
            $q->where('customer_id', $customer);
        }
        if ($from = $request->input('from')) {
            $q->whereDate('created_at', '>=', $from);
        }
        if ($to = $request->input('to')) {
            $q->whereDate('created_at', '<=', $to);
        }
        if ($request->boolean('escalated_only')) {
            $q->where('escalated', true);
        }

        $perPage = min(max((int) $request->input('per_page', 20), 1), 100);
        $paginator = $q->latest()->paginate($perPage);

        return $this->ok([
            'items' => $paginator->items(),
            'total' => $paginator->total(),
            'per_page' => $paginator->perPage(),
        ]);
    }

    public function show(int $id): JsonResponse
    {
        $request = CrmRequest::with([
            'customer',
            'assignee:id,name',
            'messages' => fn ($m) => $m->orderBy('created_at'),
            'attachments',
            'history' => fn ($h) => $h->orderBy('created_at'),
            'complaint',
            'call:id,call_id,started_at,duration_sec,status',
            'survey',
        ])->findOrFail($id);

        return $this->ok($request);
    }

    public function store(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'customer_id' => ['required', 'exists:customers,id'],
            'type' => ['required', 'string', 'max:30'],
            'subject' => ['required', 'string', 'max:200'],
            'description' => ['nullable', 'string'],
            'channel' => ['nullable', 'string', 'max:20'],
            'priority' => ['nullable', 'string', 'max:20'],
            'assignee_id' => ['nullable', 'exists:users,id'],
        ]);

        $prefix = match ($data['type']) { 'complaint' => 'CMP', default => 'REQ' };
        $data['code'] = $prefix.'-'.(2480 + CrmRequest::count() + 1);
        $data['status'] = 'new';
        $data['channel'] ??= 'phone';
        $data['priority'] ??= 'normal';
        $firstResponseMinutes = (int) (\App\Models\AppSetting::query()->where('key', 'sla_first_response')->value('value') ?: 60);
        $data['sla_due_at'] = now()->addMinutes($firstResponseMinutes);

        $model = CrmRequest::create($data);
        RequestHistory::create([
            'request_id' => $model->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'action' => 'ایجاد درخواست',
            'to_value' => Fa::requestStatus('new'),
            'created_at' => now(),
        ]);
        $audit->log('ایجاد درخواست', 'درخواست', $model->code, $request);

        return $this->ok($model->load('customer'), 201);
    }

    public function updateStatus(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'status' => ['required', 'string', 'max:30'],
            'note' => ['nullable', 'string', 'max:500'],
        ]);

        /** @var CrmRequest $model */
        $model = CrmRequest::findOrFail($id);
        $old = $model->status;
        $model->status = $data['status'];

        if (in_array($data['status'], ['resolved', 'closed'], true) && ! $model->resolved_at) {
            $model->resolved_at = now();
        }
        if ($data['status'] === 'escalated') {
            $model->escalated = true;
        }
        $model->save();

        RequestHistory::create([
            'request_id' => $model->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'action' => 'تغییر وضعیت',
            'from_value' => Fa::requestStatus($old),
            'to_value' => Fa::requestStatus($data['status']),
            'note' => $data['note'] ?? null,
            'created_at' => now(),
        ]);
        $audit->log('تغییر وضعیت درخواست', 'درخواست', $model->code, $request, ['from' => $old, 'to' => $data['status']]);

        return $this->ok($model);
    }

    public function assign(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate(['assignee_id' => ['required', 'exists:users,id']]);
        $model = CrmRequest::findOrFail($id);
        $old = $model->assignee?->name ?? 'تخصیصنیافته';
        $model->assignee_id = $data['assignee_id'];
        $model->save();

        RequestHistory::create([
            'request_id' => $model->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'action' => 'تغییر کارشناس',
            'from_value' => $old,
            'to_value' => $model->assignee?->name,
            'created_at' => now(),
        ]);
        $audit->log('تغییر کارشناس', 'درخواست', $model->code, $request);

        return $this->ok($model->load('assignee:id,name'));
    }

    public function reply(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'body' => ['required', 'string', 'max:5000'],
            'is_internal' => ['nullable', 'boolean'],
        ]);

        /** @var CrmRequest $model */
        $model = CrmRequest::findOrFail($id);
        $message = RequestMessage::create([
            'request_id' => $model->id,
            'actor_type' => ($data['is_internal'] ?? false) ? 'system' : 'agent',
            'actor_id' => $request->user()?->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'body' => $data['body'],
            'is_internal' => (bool) ($data['is_internal'] ?? false),
        ]);

        if (! $model->first_response_at && ! ($data['is_internal'] ?? false)) {
            $model->first_response_at = now();
            $model->status = $model->status === 'new' ? 'in_progress' : $model->status;
            $model->save();
        }
        $audit->log('ارسال پاسخ', 'درخواست', $model->code, $request);

        return $this->ok($message, 201);
    }

    public function history(int $id): JsonResponse
    {
        $model = CrmRequest::findOrFail($id);

        return $this->ok($model->history()->orderByDesc('created_at')->get());
    }
}
