<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\Complaint;
use App\Models\ComplaintFollowup;
use App\Models\CrmRequest;
use App\Models\RequestHistory;
use App\Models\IvrMenu;
use App\Services\Audit\AuditLogger;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class IvrController extends Controller
{
    use ApiResponse;

    public function index(): JsonResponse
    {
        $items = IvrMenu::orderByRaw("CASE WHEN menu_key = '0' THEN 1 WHEN menu_key = '9' THEN 2 ELSE 0 END")->get();

        return $this->ok([
            'items' => $items,
            'summary' => [
                'total' => $items->count(),
                'active' => $items->where('enabled', true)->count(),
                'hits' => $items->sum('hits'),
                'avg_handle_sec' => round((float) $items->avg('avg_handle_sec')),
            ],
        ]);
    }

    public function update(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'label' => ['sometimes', 'string', 'max:100'],
            'description' => ['sometimes', 'nullable', 'string'],
            'action' => ['sometimes', 'string', 'max:30'],
            'target' => ['sometimes', 'nullable', 'string', 'max:100'],
            'enabled' => ['sometimes', 'boolean'],
            'timeout_sec' => ['sometimes', 'integer', 'min:1', 'max:300'],
        ]);

        $menu = IvrMenu::findOrFail($id);
        $menu->update($data);
        $audit->log('ویرایش منوی IVR', 'تلفن گویا', $menu->menu_key, $request, $data);

        return $this->ok($menu);
    }

    /**
     * بند ۶-۲ — ثبت واقعی شکایت از کلید اختصاصی تلفن گویا.
     */
    public function registerComplaint(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'customer_id' => ['required', 'exists:customers,id'],
            'subject' => ['required', 'string', 'max:200'],
            'description' => ['nullable', 'string', 'max:2000'],
            'severity' => ['nullable', 'in:low,medium,high,critical'],
        ]);

        $menu = IvrMenu::findOrFail($id);
        $code = 'CMP-'.(2600 + CrmRequest::where('type', 'complaint')->count() + 1);

        $crmRequest = CrmRequest::create([
            'code' => $code,
            'customer_id' => $data['customer_id'],
            'type' => 'complaint',
            'subject' => $data['subject'],
            'description' => $data['description'] ?? null,
            'channel' => 'ivr',
            'priority' => 'high',
            'status' => 'new',
            'sla_due_at' => now()->addHours(24),
        ]);

        $complaint = Complaint::create([
            'code' => 'CMP-'.str_pad((string) $crmRequest->id, 4, '0', STR_PAD_LEFT).'-IVR',
            'request_id' => $crmRequest->id,
            'customer_id' => $data['customer_id'],
            'subject' => $data['subject'],
            'description' => $data['description'] ?? null,
            'severity' => $data['severity'] ?? 'high',
            'status' => 'registered',
            'sla_due_at' => now()->addHours(24),
        ]);

        ComplaintFollowup::create([
            'complaint_id' => $complaint->id,
            'actor_name' => $request->user()?->name ?? 'تلفن گویا',
            'action' => 'ثبت شکایت از تلفن گویا',
            'note' => 'کلید '.$menu->menu_key.' — '.$menu->label,
            'created_at' => now(),
        ]);

        RequestHistory::create([
            'request_id' => $crmRequest->id,
            'actor_name' => $request->user()?->name ?? 'تلفن گویا',
            'action' => 'ثبت از تلفن گویا',
            'to_value' => 'new',
            'note' => 'کلید '.$menu->menu_key.
                ' — '.$menu->label,
            'created_at' => now(),
        ]);

        $menu->increment('hits');
        $audit->log('ثبت شکایت از تلفن گویا', 'تلفن گویا', $menu->menu_key, $request, ['request' => $crmRequest->code]);

        return $this->ok([
            'complaint' => $complaint->load('customer:id,name,code'),
            'request' => $crmRequest,
        ], 201);
    }
}
