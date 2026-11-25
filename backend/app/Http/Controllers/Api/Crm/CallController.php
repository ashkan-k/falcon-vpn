<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\Call;
use App\Models\Customer;
use App\Services\Audit\AuditLogger;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class CallController extends Controller
{
    use ApiResponse;

    public function index(Request $request): JsonResponse
    {
        $q = Call::query()->with(['customer:id,code,name', 'agent:id,name']);

        if ($search = trim((string) $request->input('q', ''))) {
            $q->where(function ($inner) use ($search) {
                $inner->where('call_id', 'like', "%{$search}%")
                    ->orWhere('phone', 'like', "%{$search}%")
                    ->orWhereHas('customer', fn ($c) => $c->where('name', 'like', "%{$search}%"));
            });
        }
        foreach (['status', 'ivr_key', 'direction'] as $field) {
            if ($value = $request->input($field)) {
                $q->where($field, $value);
            }
        }
        if ($agent = $request->input('agent_id')) {
            $q->where('agent_id', $agent);
        }
        if ($from = $request->input('from')) {
            $q->whereDate('started_at', '>=', $from);
        }
        if ($to = $request->input('to')) {
            $q->whereDate('started_at', '<=', $to);
        }

        $perPage = min(max((int) $request->input('per_page', 20), 1), 100);
        $paginator = $q->latest('started_at')->paginate($perPage);

        return $this->ok([
            'items' => $paginator->items(),
            'total' => $paginator->total(),
        ]);
    }

    public function show(int $id): JsonResponse
    {
        return $this->ok(Call::with(['customer', 'agent:id,name', 'request:id,code,subject', 'survey'])->findOrFail($id));
    }

    public function store(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'phone' => ['required', 'string', 'max:30'],
            'customer_id' => ['nullable', 'exists:customers,id'],
            'customer_code' => ['nullable', 'string', 'max:30'],
            'direction' => ['nullable', 'in:inbound,outbound'],
            'ivr_key' => ['nullable', 'string', 'max:5'],
            'ivr_path' => ['nullable', 'string', 'max:200'],
            'status' => ['nullable', 'in:answered,missed,abandoned,voicemail,callback'],
            'duration_sec' => ['nullable', 'integer', 'min:0'],
            'wait_sec' => ['nullable', 'integer', 'min:0'],
            'notes' => ['nullable', 'string', 'max:1000'],
        ]);

        $customer = null;
        if (! empty($data['customer_id'])) {
            $customer = Customer::find($data['customer_id']);
        } elseif (! empty($data['customer_code'])) {
            $code = trim($data['customer_code']);
            $customer = Customer::where('code', $code)
                ->orWhere('code', 'like', "%{$code}%")
                ->orWhere('phone', $code)
                ->first();
        }
        $customer ??= Customer::where('phone', $data['phone'])->first();

        unset($data['customer_code']);
        $data['call_id'] = 'CALL-' . (90210 + (int) Call::max('id') + 1);
        $data['customer_id'] = $customer?->id;
        $data['direction'] ??= 'inbound';
        $data['status'] ??= 'answered';
        $data['ivr_key'] ??= '0';
        $data['started_at'] = now();

        $call = Call::create($data);
        $audit->log('ثبت تماس', 'تماس', $call->call_id, $request, ['phone' => $call->phone]);

        return $this->ok($call->load('customer:id,code,name'), 201);
    }
}
