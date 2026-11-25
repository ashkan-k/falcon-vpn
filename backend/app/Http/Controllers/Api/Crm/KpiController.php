<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\CrmRequest;
use App\Models\KpiSnapshot;
use Illuminate\Http\JsonResponse;

class KpiController extends Controller
{
    use ApiResponse;

    public function index(): JsonResponse
    {
        return $this->ok([
            'items' => KpiSnapshot::orderBy('id')->get(),
            'by_type' => $this->byType(),
            'categories' => KpiSnapshot::select('category')->distinct()->pluck('category'),
        ]);
    }

    private function byType(): array
    {
        return CrmRequest::query()
            ->select('type')
            ->selectRaw('COUNT(*) as total')
            ->selectRaw('SUM(CASE WHEN first_response_at IS NOT NULL THEN 1 ELSE 0 END) as responded')
            ->selectRaw('SUM(CASE WHEN resolved_at IS NOT NULL THEN 1 ELSE 0 END) as resolved')
            ->selectRaw('SUM(CASE WHEN escalated = 1 THEN 1 ELSE 0 END) as escalated')
            ->groupBy('type')
            ->get()
            ->map(fn ($r) => [
                'type' => $r->type,
                'total' => (int) $r->total,
                'responded' => (int) $r->responded,
                'resolved' => (int) $r->resolved,
                'escalated' => (int) $r->escalated,
                'avg_response_min' => round((float) CrmRequest::where('type', $r->type)
                    ->whereNotNull('first_response_at')->get()
                    ->avg(fn ($x) => $x->created_at->diffInMinutes($x->first_response_at)), 1),
            ])->values()->all();
    }
}
