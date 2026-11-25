<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\Customer;
use App\Services\Audit\AuditLogger;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class CustomerController extends Controller
{
    use ApiResponse;

    public function index(Request $request): JsonResponse
    {
        $q = Customer::query()->with('owner:id,name');

        if ($search = trim((string) $request->input('q', ''))) {
            $q->where(function ($inner) use ($search) {
                $inner->where('name', 'like', "%{$search}%")
                    ->orWhere('code', 'like', "%{$search}%")
                    ->orWhere('phone', 'like', "%{$search}%");
            });
        }
        foreach (['status', 'type', 'city'] as $field) {
            if ($value = $request->input($field)) {
                $q->where($field, $value);
            }
        }

        $perPage = min(max((int) $request->input('per_page', 20), 1), 100);
        // مشتری تازه‌ثبت‌شده بدون تماس، باید بالای فهرست دیده شود (نه انتهای لیست)
        $paginator = $q->orderByRaw('COALESCE(last_contact_at, created_at) DESC')->paginate($perPage);

        return $this->ok([
            'items' => $paginator->items(),
            'total' => $paginator->total(),
        ]);
    }

    public function show(int $id): JsonResponse
    {
        $customer = Customer::with(['owner:id,name', 'contacts'])->findOrFail($id);

        return $this->ok([
            ...$customer->toArray(),
            'requests' => $customer->requests()->latest()->limit(50)->get(),
            'complaints' => $customer->complaints()->latest()->limit(50)->get(),
            'calls' => $customer->calls()->latest('started_at')->limit(50)->get(),
            'surveys' => $customer->surveys()->latest()->limit(50)->get(),
            'timeline' => $this->timeline($customer),
        ]);
    }

    public function store(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'name' => ['required', 'string', 'max:200'],
            'type' => ['nullable', 'in:individual,merchant'],
            'status' => ['nullable', 'in:active,inactive,blocked,prospect'],
            'phone' => ['nullable', 'string', 'max:30'],
            'email' => ['nullable', 'email'],
            'national_id' => ['nullable', 'string', 'max:20'],
            'company' => ['nullable', 'string', 'max:200'],
            'city' => ['nullable', 'string', 'max:60'],
            'address' => ['nullable', 'string'],
            'owner_id' => ['nullable', 'exists:users,id'],
            'tags' => ['nullable', 'array'],
        ]);

        $data['code'] = $this->nextCode();
        $customer = Customer::create($data);
        $audit->log('ایجاد مشتری', 'مشتری', $customer->code, $request);

        return $this->ok($customer->fresh(), 201);
    }

    /** کد یکتای بعدی مشتری — مقاوم در برابر حذف رکوردها */
    private function nextCode(): string
    {
        $n = 10240 + (int) Customer::max('id') + 1;
        do {
            $code = 'C-'.$n;
            $n++;
        } while (Customer::where('code', $code)->exists());

        return $code;
    }

    public function update(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'name' => ['sometimes', 'string', 'max:200'],
            'status' => ['sometimes', 'in:active,inactive,blocked,prospect'],
            'phone' => ['sometimes', 'nullable', 'string', 'max:30'],
            'email' => ['sometimes', 'nullable', 'email'],
            'city' => ['sometimes', 'nullable', 'string', 'max:60'],
            'address' => ['sometimes', 'nullable', 'string'],
            'owner_id' => ['sometimes', 'nullable', 'exists:users,id'],
            'tags' => ['sometimes', 'nullable', 'array'],
        ]);

        $customer = Customer::findOrFail($id);
        $customer->update($data);
        $audit->log('ویرایش مشتری', 'مشتری', $customer->code, $request, $data);

        return $this->ok($customer);
    }

    private function timeline(Customer $customer): array
    {
        $items = [];

        foreach ($customer->requests()->get() as $r) {
            $items[] = ['kind' => 'request', 'at' => $r->created_at, 'title' => "درخواست {$r->code}: {$r->subject}", 'status' => $r->status];
        }
        foreach ($customer->complaints()->get() as $c) {
            $items[] = ['kind' => 'complaint', 'at' => $c->created_at, 'title' => "شکایت {$c->code}: {$c->subject}", 'status' => $c->status];
        }
        foreach ($customer->calls()->get() as $c) {
            $items[] = ['kind' => 'call', 'at' => $c->started_at, 'title' => "تماس {$c->call_id} — {$c->ivr_path}", 'status' => $c->status];
        }
        foreach ($customer->surveys()->get() as $s) {
            $items[] = ['kind' => 'survey', 'at' => $s->created_at, 'title' => 'نظرسنجی: امتیاز '.$s->score.' از ۵', 'status' => $s->level];
        }

        usort($items, fn ($a, $b) => $b['at']->timestamp <=> $a['at']->timestamp);

        return array_map(fn ($i) => [...$i, 'at' => $i['at']->toISOString()], $items);
    }
}
