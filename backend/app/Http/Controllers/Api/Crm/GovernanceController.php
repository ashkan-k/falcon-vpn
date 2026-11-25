<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\AmlAssessment;
use App\Models\ClauseEvidence;
use App\Models\ImprovementAction;
use App\Models\JobDescription;
use App\Models\KnowledgeArticle;
use App\Models\OutsourcingContract;
use App\Models\ServiceChannel;
use App\Models\TrainingCourse;
use App\Models\WorkShift;
use App\Services\Audit\AuditLogger;
use App\Support\Fa;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Storage;

class GovernanceController extends Controller
{
    use ApiResponse;

    /* ================= بند ۵-۱-۳ — کانال‌های ارتباطی ================= */

    public function channels(): JsonResponse
    {
        $items = ServiceChannel::orderBy('sort_order')->get();

        return $this->ok([
            'items' => $items,
            'summary' => [
                'total' => $items->count(),
                'active' => $items->where('active', true)->count(),
                'always_on' => $items->filter(fn ($c) => str_contains($c->availability ?? '', '۲۴'))->count(),
            ],
        ]);
    }

    /* ================= بند ۵-۱-۷ و ۵-۳-۲ — پایگاه دانش ================= */

    public function knowledge(Request $request): JsonResponse
    {
        $q = KnowledgeArticle::query();
        if ($search = trim((string) $request->input('q', ''))) {
            $q->where(function ($inner) use ($search) {
                $inner->where('title', 'like', "%{$search}%")
                    ->orWhere('keywords', 'like', "%{$search}%")
                    ->orWhere('category', 'like', "%{$search}%");
            });
        }
        if ($category = $request->input('category')) {
            $q->where('category', $category);
        }

        $items = $q->orderByDesc('usage_count')->get();

        return $this->ok([
            'items' => $items,
            'categories' => KnowledgeArticle::query()->distinct()->orderBy('category')->pluck('category'),
            'summary' => [
                'total' => KnowledgeArticle::count(),
                'published' => KnowledgeArticle::where('status', 'published')->count(),
                'usage' => (int) KnowledgeArticle::sum('usage_count'),
            ],
        ]);
    }

    public function storeKnowledge(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'category' => ['required', 'string', 'max:40'],
            'title' => ['required', 'string', 'max:160'],
            'problem' => ['required', 'string'],
            'resolution' => ['required', 'string'],
            'escalation_level' => ['nullable', 'string', 'max:60'],
            'keywords' => ['nullable', 'string', 'max:200'],
        ]);
        $data['code'] = 'KB-'.str_pad((string) (KnowledgeArticle::count() + 1), 3, '0', STR_PAD_LEFT);
        $data['owner'] = $request->user()?->name;
        $data['status'] = 'published';
        $data['reviewed_at'] = now();

        $article = KnowledgeArticle::create($data);
        $audit->log('افزودن مقاله پایگاه دانش', 'پایگاه دانش', $article->code, $request);

        return $this->ok($article, 201);
    }

    public function useKnowledge(int $id, AuditLogger $audit): JsonResponse
    {
        $article = KnowledgeArticle::findOrFail($id);
        $article->increment('usage_count');
        $audit->log('استفاده از مقاله پایگاه دانش', 'پایگاه دانش', $article->code, request());

        return $this->ok($article);
    }

    public function updateKnowledge(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'category' => ['sometimes', 'string', 'max:40'],
            'title' => ['sometimes', 'string', 'max:160'],
            'problem' => ['sometimes', 'string'],
            'resolution' => ['sometimes', 'string'],
            'escalation_level' => ['sometimes', 'nullable', 'string', 'max:60'],
            'keywords' => ['sometimes', 'nullable', 'string', 'max:200'],
            'status' => ['sometimes', 'in:draft,published,archived'],
        ]);

        $article = KnowledgeArticle::findOrFail($id);
        $oldStatus = $article->status;
        $article->update($data + ['reviewed_at' => now()]);

        $audit->log('ویرایش مقاله پایگاه دانش', 'پایگاه دانش', $article->code, $request, [
            'status_from' => Fa::of(Fa::KNOWLEDGE_STATUS, $oldStatus),
            'status_to' => Fa::of(Fa::KNOWLEDGE_STATUS, $article->status),
        ]);

        return $this->ok($article);
    }

    public function deleteKnowledge(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $article = KnowledgeArticle::findOrFail($id);
        $audit->log('آرشیو مقاله پایگاه دانش', 'پایگاه دانش', $article->code, $request);
        $article->update(['status' => 'archived']);

        return $this->ok($article);
    }

    /* ================= بند ۵-۲-۱ تا ۵-۲-۵ — منابع انسانی ================= */

    public function workforce(): JsonResponse
    {
        $shifts = WorkShift::orderBy('start_time')->get();
        $jobs = JobDescription::orderBy('code')->get();
        $trainings = TrainingCourse::orderByDesc('held_on')->get();

        $covered = [];
        foreach ($shifts as $shift) {
            foreach (($shift->days ?? []) as $day) {
                $covered[$day] = true;
            }
        }

        return $this->ok([
            'shifts' => $shifts,
            'jobs' => $jobs,
            'trainings' => $trainings,
            'summary' => [
                'shifts' => $shifts->count(),
                'published' => $shifts->where('published', true)->count(),
                'week_coverage' => count($covered),
                'jobs' => $jobs->count(),
                'trainings' => $trainings->count(),
                'avg_effectiveness' => round((float) $trainings->avg('effectiveness'), 1),
                'agents_total' => (int) $shifts->sum('agents_count'),
                'backups_total' => (int) $shifts->sum('backup_count'),
            ],
        ]);
    }

    /* ================= بند ۷-۱ تا ۷-۵ — برون‌سپاری ================= */

    public function outsourcing(): JsonResponse
    {
        $items = OutsourcingContract::orderBy('code')->get();

        return $this->ok([
            'items' => $items,
            'summary' => [
                'total' => $items->count(),
                'active' => $items->where('status', 'active')->count(),
                'nda' => $items->where('nda_signed', true)->count(),
                'sla' => $items->where('sla_signed', true)->count(),
                'avg_score' => round((float) $items->where('score', '>', 0)->avg('score'), 1),
                'next_audit' => $items->whereNotNull('next_audit_on')->sortBy('next_audit_on')->first()?->next_audit_on,
            ],
        ]);
    }

    /* ================= بند ۵-۱-۹ — خودارزیابی امنیت و AML ================= */

    public function aml(): JsonResponse
    {
        $items = AmlAssessment::orderBy('id')->get();
        $yes = $items->where('answer', 'yes')->count();
        $partial = $items->where('answer', 'partial')->count();

        return $this->ok([
            'items' => $items,
            'summary' => [
                'total' => $items->count(),
                'yes' => $yes,
                'partial' => $partial,
                'no' => $items->where('answer', 'no')->count(),
                'score' => $items->count() ? round((($yes + $partial * 0.5) / $items->count()) * 100, 1) : 0,
            ],
        ]);
    }

    public function updateAml(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'answer' => ['required', 'in:yes,partial,no'],
            'evidence' => ['nullable', 'string', 'max:1000'],
            'owner' => ['nullable', 'string', 'max:80'],
        ]);

        $row = AmlAssessment::findOrFail($id);
        $old = $row->answer;
        $row->update($data + ['assessed_on' => now()->toDateString()]);
        $audit->log('بروزرسانی خودارزیابی', 'انطباق', "بند {$row->clause} — {$row->item}", $request, [
            'from' => Fa::of(Fa::AML_ANSWER, $old),
            'to' => Fa::of(Fa::AML_ANSWER, $row->answer),
        ]);

        return $this->ok($row);
    }

    /* ================= بند ۵-۳-۳ و ۶-۵ — اقدامات اصلاحی ================= */

    public function improvements(): JsonResponse
    {
        $items = ImprovementAction::orderByDesc('due_on')->get();

        return $this->ok([
            'items' => $items,
            'summary' => [
                'total' => $items->count(),
                'open' => $items->whereIn('status', ['open', 'in_progress'])->count(),
                'done' => $items->where('status', 'done')->count(),
            ],
        ]);
    }

    public function updateImprovement(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'status' => ['required', 'in:open,in_progress,done'],
            'result' => ['nullable', 'string', 'max:500'],
        ]);

        $action = ImprovementAction::findOrFail($id);
        $action->update($data);
        $audit->log('بروزرسانی اقدام اصلاحی', 'بهبود فرآیند', $action->title, $request, $data);

        return $this->ok($action);
    }

    /* ================= مدارک و شواهد انطباق هر بند ================= */

    /** فهرست مدارک، به تفکیک بند سند الزامات */
    public function evidence(Request $request): JsonResponse
    {
        $q = ClauseEvidence::query();
        if ($clause = trim((string) $request->input('clause', ''))) {
            $q->where('clause', $clause);
        }

        $items = $q->orderByDesc('id')->get();
        $byClause = [];
        foreach (ClauseEvidence::query()->selectRaw('clause, count(*) as c')->groupBy('clause')->pluck('c', 'clause') as $key => $count) {
            $byClause[$key] = (int) $count;
        }

        return $this->ok([
            'items' => $items,
            'by_clause' => $byClause,
            'summary' => [
                'total' => array_sum($byClause),
                'clauses_covered' => count($byClause),
                'expired' => $items->where('expired', true)->count(),
            ],
        ]);
    }

    /** بارگذاری سند شاهد (PDF/تصویر/Word/Excel تا ۱۰ مگابایت) */
    public function storeEvidence(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'clause' => ['required', 'string', 'max:20'],
            'title' => ['required', 'string', 'max:180'],
            'effective_date' => ['nullable', 'date'],
            'expires_at' => ['nullable', 'date', 'after:effective_date'],
            'file' => ['required', 'file', 'max:10240', 'mimes:pdf,jpg,jpeg,png,webp,doc,docx,xls,xlsx'],
        ]);

        $file = $request->file('file');
        $stored = $file->storeAs(
            'evidence',
            now()->format('Ymd-His') . '-' . preg_replace('/[^A-Za-z0-9._-]/', '_', $file->getClientOriginalName()),
            'local'
        );

        $row = ClauseEvidence::create([
            'clause' => $data['clause'],
            'title' => $data['title'],
            'original_name' => $file->getClientOriginalName(),
            'path' => $stored,
            'mime' => $file->getClientMimeType(),
            'size' => $file->getSize(),
            'effective_date' => $data['effective_date'] ?? null,
            'expires_at' => $data['expires_at'] ?? null,
            'uploaded_by' => $request->user()?->id,
        ]);

        $audit->log('بارگذاری سند شاهد انطباق', 'انطباق', "بند {$row->clause} — {$row->title}", $request, [
            'file' => $row->original_name,
        ]);

        return $this->ok($row, 201);
    }

    /** دانلود سند شاهد با احراز هویت */
    public function downloadEvidence(int $id)
    {
        $row = ClauseEvidence::findOrFail($id);
        abort_unless(Storage::disk('local')->exists($row->path), 404, 'فایل سند یافت نشد.');

        return Storage::disk('local')->download($row->path, $row->original_name);
    }

    public function deleteEvidence(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $row = ClauseEvidence::findOrFail($id);
        Storage::disk('local')->delete($row->path);
        $audit->log('حذف سند شاهد انطباق', 'انطباق', "بند {$row->clause} — {$row->title}", $request, [
            'file' => $row->original_name,
        ]);
        $row->delete();

        return $this->ok(['deleted' => true]);
    }
}
