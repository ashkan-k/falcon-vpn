<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\Complaint;
use App\Models\ComplaintFollowup;
use App\Models\CrmRequest;
use App\Services\Audit\AuditLogger;
use App\Support\Fa;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class ComplaintController extends Controller
{
    use ApiResponse;

    public function index(Request $request): JsonResponse
    {
        $q = Complaint::query()->with(['customer:id,code,name', 'request:id,code,status', 'owner:id,name']);

        if ($search = trim((string) $request->input('q', ''))) {
            $q->where(function ($inner) use ($search) {
                $inner->where('subject', 'like', "%{$search}%")
                    ->orWhereHas('customer', fn ($c) => $c->where('name', 'like', "%{$search}%"));
            });
        }
        foreach (['status', 'severity', 'sla_state'] as $field) {
            if ($value = $request->input($field)) {
                $q->where($field, $value);
            }
        }
        if ($from = $request->input('from')) {
            $q->whereDate('created_at', '>=', $from);
        }
        if ($to = $request->input('to')) {
            $q->whereDate('created_at', '<=', $to);
        }

        $perPage = min(max((int) $request->input('per_page', 20), 1), 100);
        $paginator = $q->latest()->paginate($perPage);

        return $this->ok([
            'items' => $paginator->items(),
            'total' => $paginator->total(),
        ]);
    }

    public function show(int $id): JsonResponse
    {
        $complaint = Complaint::with([
            'customer',
            'request',
            'owner:id,name',
            'followups' => fn ($f) => $f->orderBy('created_at'),
        ])->findOrFail($id);

        return $this->ok([
            ...$complaint->toArray(),
            'messages' => $complaint->request?->messages()->orderBy('created_at')->get() ?? [],
        ]);
    }

    public function store(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'customer_id' => ['required', 'exists:customers,id'],
            'subject' => ['required', 'string', 'max:200'],
            'description' => ['nullable', 'string', 'max:2000'],
            'severity' => ['nullable', 'in:low,medium,high,critical'],
            'owner_id' => ['nullable', 'exists:users,id'],
            'request_id' => ['nullable', 'exists:requests,id'],
        ]);

        $data['severity'] ??= 'medium';

        // هر شکایت باید به یک درخواست متصل باشد؛ اگر درخواستی انتخاب نشده باشد،
        // یک درخواست از نوع «شکایت» برای همان مشتری ساخته می‌شود.
        if (empty($data['request_id'])) {
            $req = CrmRequest::create([
                'code' => $this->nextRequestCode(),
                'customer_id' => $data['customer_id'],
                'subject' => $data['subject'],
                'description' => $data['description'] ?? null,
                'type' => 'complaint',
                'channel' => 'phone',
                'priority' => $data['severity'] === 'critical' ? 'urgent' : 'high',
                'status' => 'in_progress',
                'assignee_id' => $data['owner_id'] ?? $request->user()?->id,
                'sla_due_at' => now()->addHours(24),
            ]);
            $data['request_id'] = $req->id;
        }

        $data['code'] = $this->nextComplaintCode();
        $data['status'] = 'registered';
        $data['sla_due_at'] = now()->addHours(24);
        $data['owner_id'] ??= $request->user()?->id;

        $complaint = Complaint::create($data);

        ComplaintFollowup::create([
            'complaint_id' => $complaint->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'action' => 'ثبت شکایت',
            'note' => $data['description'] ?? null,
            'created_at' => now(),
        ]);
        $audit->log('ثبت شکایت', 'شکایت', $complaint->code, $request, [
            'customer' => $complaint->customer?->name,
            'severity' => Fa::of(Fa::SEVERITY, $complaint->severity),
        ]);

        return $this->ok($complaint->fresh()->load('customer:id,code,name', 'owner:id,name'), 201);
    }

    /** کد یکتای بعدی برای شکایت */
    private function nextComplaintCode(): string
    {
        $n = (int) Complaint::max('id') + 1;
        do {
            $code = 'CMP-'.str_pad((string) $n, 4, '0', STR_PAD_LEFT);
            $n++;
        } while (Complaint::where('code', $code)->exists());

        return $code;
    }

    /** کد یکتای بعدی برای درخواست */
    private function nextRequestCode(): string
    {
        $n = (int) CrmRequest::max('id') + 1;
        do {
            $code = 'REQ-'.str_pad((string) $n, 4, '0', STR_PAD_LEFT);
            $n++;
        } while (CrmRequest::where('code', $code)->exists());

        return $code;
    }

    public function updateStatus(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'status' => ['required', 'string', 'max:30'],
            'note' => ['nullable', 'string', 'max:1000'],
            'satisfied' => ['nullable', 'boolean'],
        ]);

        /** @var Complaint $complaint */
        $complaint = Complaint::findOrFail($id);
        $old = $complaint->status;
        $complaint->status = $data['status'];

        if (array_key_exists('satisfied', $data)) {
            $complaint->satisfied = (bool) $data['satisfied'];
        }
        if ($data['status'] === 'satisfied') {
            $complaint->satisfied = true;
        }
        if (! empty($data['note'])) {
            $complaint->resolution_note = $data['note'];
        }
        $complaint->save();

        if ($complaint->request && ! in_array($data['status'], ['registered', 'investigating'], true)) {
            $complaint->request->update([
                'status' => $data['status'] === 'satisfied' ? 'resolved' : 'in_progress',
            ]);
        }

        ComplaintFollowup::create([
            'complaint_id' => $complaint->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'action' => 'تغییر وضعیت: '.Fa::complaintStatus($data['status']),
            'note' => $data['note'] ?? null,
            'created_at' => now(),
        ]);
        $audit->log('تغییر وضعیت شکایت', 'شکایت', $complaint->code, $request, ['from' => Fa::complaintStatus($old), 'to' => Fa::complaintStatus($data['status'])]);

        return $this->ok($complaint->load('followups'));
    }

    public function followup(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'action' => ['required', 'string', 'max:60'],
            'note' => ['nullable', 'string', 'max:1000'],
        ]);

        $complaint = Complaint::findOrFail($id);
        $followup = ComplaintFollowup::create([
            'complaint_id' => $complaint->id,
            'actor_name' => $request->user()?->name ?? 'سیستم',
            'action' => $data['action'],
            'note' => $data['note'] ?? null,
            'created_at' => now(),
        ]);
        $audit->log('ثبت پیگیری شکایت', 'شکایت', $complaint->code, $request);

        return $this->ok($followup, 201);
    }
}
