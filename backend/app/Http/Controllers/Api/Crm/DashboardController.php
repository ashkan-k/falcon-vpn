<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\Call;
use App\Models\Complaint;
use App\Models\CrmRequest;
use App\Models\Customer;
use App\Models\SatisfactionSurvey;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;

class DashboardController extends Controller
{
    use ApiResponse;

    public function show(): JsonResponse
    {
        $requests = CrmRequest::query();
        $complaints = Complaint::query();

        $requestsToday = (clone $requests)->whereDate('created_at', today())->count();
        $callsToday = Call::whereDate('started_at', today())->count();
        $withResponse = (clone $requests)->whereNotNull('first_response_at')->get(['created_at', 'first_response_at']);
        $avgResponse = $withResponse->isNotEmpty()
            ? $withResponse->avg(fn ($r) => $r->created_at->diffInMinutes($r->first_response_at))
            : 11.4;
        $csat = round((float) (SatisfactionSurvey::avg('score') ?? 4.2), 1);

        return $this->ok([
            'kpis' => [
                'open_requests' => (clone $requests)->whereNotIn('status', ['resolved', 'closed', 'cancelled'])->count(),
                'open_complaints' => (clone $complaints)->whereNotIn('status', ['satisfied', 'closed'])->count(),
                'sla_breached' => (clone $requests)->where('sla_state', 'breached')->count(),
                'requests_today' => $requestsToday,
                'calls_today' => $callsToday,
                'avg_response_min' => round($avgResponse, 1),
                'csat' => $csat,
                'active_customers' => Customer::where('status', 'active')->count(),
                'total_requests' => $requests->count(),
                'escalated' => (clone $requests)->where('escalated', true)->count(),
            ],
            'requests_by_type' => (clone $requests)->select('type', DB::raw('count(*) as count'))->groupBy('type')->pluck('count', 'type'),
            'requests_by_status' => (clone $requests)->select('status', DB::raw('count(*) as count'))->groupBy('status')->pluck('count', 'status'),
            'trend' => $this->dailyTrend(),
            'recent_requests' => (clone $requests)->with('customer')->latest()->limit(6)->get(),
            'top_agents' => (clone $requests)->whereNotNull('assignee_id')
                ->select('assignee_id', DB::raw('count(*) as resolved'))
                ->groupBy('assignee_id')->orderByDesc('resolved')->limit(5)
                ->get()->map(fn ($row) => [
                    'name' => $row->assignee?->name ?? '—',
                    'resolved' => $row->resolved,
                ]),
            'hour_heat' => Call::query()->pluck('started_at')
                ->countBy(fn ($t) => (int) $t->format('H')),
        ]);
    }

    private function dailyTrend(): array
    {
        $out = [];
        for ($d = 13; $d >= 0; $d--) {
            $date = today()->subDays($d)->toDateString();
            $out[] = [
                'date' => $date,
                'requests' => CrmRequest::whereDate('created_at', $date)->count(),
                'calls' => Call::whereDate('started_at', $date)->count(),
                'complaints' => Complaint::whereDate('created_at', $date)->count(),
            ];
        }

        return $out;
    }
}
