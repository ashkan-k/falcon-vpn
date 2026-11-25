<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\AmlAssessment;
use App\Models\AuditLog;
use App\Models\Call;
use App\Models\Complaint;
use App\Models\Customer;
use App\Models\CrmRequest;
use App\Models\ImprovementAction;
use App\Models\KnowledgeArticle;
use App\Models\OutsourcingContract;
use App\Models\SatisfactionSurvey;
use App\Models\User;
use App\Support\Export\PdfWriter;
use App\Support\Export\XlsxWriter;
use App\Support\Fa;
use App\Support\Jalali;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\BinaryFileResponse;

/**
 * موتور یکپارچهٔ خروجی: CSV / Excel (xlsx) / PDF
 * همهٔ ستون‌ها فارسی، تاریخ‌ها شمسی و به ترتیب تاریخ-ساعت، مقادیر شمارشی با معادل فارسی.
 */
class ExportController extends Controller
{
    /** نگاشت مجموعه‌داده به ماژول مجاز */
    private const MODULES = [
        'requests' => 'requests',
        'complaints' => 'complaints',
        'calls' => 'calls',
        'customers' => 'customers',
        'users' => 'users',
        'audit' => 'audit',
        'surveys' => 'surveys',
        'knowledge' => 'knowledge',
        'outsourcing' => 'outsourcing',
        'aml' => 'compliance',
        'improvements' => 'knowledge',
        'compliance' => 'compliance',
        'ivr' => 'ivr',
        'reports' => 'reports',
    ];

    public function download(Request $request, string $dataset)
    {
        $module = self::MODULES[$dataset] ?? null;
        abort_if($module === null, 404, 'مجموعه‌دادهٔ خروجی ناشناخته است.');
        abort_unless($request->user()?->canAccess($module), 403, 'برای این خروجی دسترسی ندارید.');

        $format = strtolower((string) $request->input('format', 'xlsx'));
        if (! in_array($format, ['csv', 'xlsx', 'pdf'], true)) {
            $format = 'xlsx';
        }

        [$title, $columns, $rows] = $this->build($dataset, $request);
        $stamp = $this->stamp();
        $base = 'finopal-'.$dataset.'-'.$stamp;

        return match ($format) {
            'csv' => $this->csv($base, $columns, $rows),
            'pdf' => $this->pdf($title, $request, $base, $columns, $rows, $dataset),
            default => $this->xlsx($title, $base, $columns, $rows),
        };
    }

    /* ================= ساخت داده ================= */

    /** @return array{0:string,1:array,2:array} [عنوان، ستون‌ها، ردیف‌ها] */
    private function build(string $dataset, Request $request): array
    {
        return match ($dataset) {
            'requests' => $this->requests($request),
            'complaints' => $this->complaints($request),
            'calls' => $this->calls($request),
            'customers' => $this->customers($request),
            'users' => $this->users(),
            'audit' => $this->audit($request),
            'surveys' => $this->surveys($request),
            'knowledge' => $this->knowledge(),
            'outsourcing' => $this->outsourcing(),
            'aml' => $this->aml(),
            'improvements' => $this->improvements(),
            'compliance' => $this->compliance(),
            'ivr' => $this->ivr(),
            default => $this->reports($request),
        };
    }

    private function requests(Request $request): array
    {
        $q = CrmRequest::query()->with('customer:id,name,code,phone');
        $this->dateRange($q, $request, 'created_at');

        if ($status = $request->input('status')) {
            $q->where('status', $status);
        }
        if ($type = $request->input('type')) {
            $q->where('type', $type);
        }

        $rows = $q->latest()->limit(10000)->get()->map(fn (CrmRequest $r) => [
            Jalali::faDigits((string) $r->code),
            $r->customer?->name ?? $r->customer_name ?? '—',
            Fa::of(Fa::REQUEST_TYPE, $r->type),
            $r->subject,
            Fa::requestStatus($r->status),
            Fa::of(Fa::PRIORITY, $r->priority),
            Fa::of(Fa::CHANNEL, $r->channel),
            $r->assignee_name ?: '—',
            Jalali::dateTime($r->created_at),
            Jalali::dateTime($r->first_response_at),
            Jalali::dateTime($r->resolved_at),
            Fa::of(Fa::SLA_STATE, $r->sla_state),
        ])->all();

        return ['گزارش درخواست‌ها', [
            ['label' => 'کد درخواست'],
            ['label' => 'مشتری'],
            ['label' => 'نوع'],
            ['label' => 'موضوع', 'width' => 38],
            ['label' => 'وضعیت'],
            ['label' => 'اولویت'],
            ['label' => 'کانال'],
            ['label' => 'کارشناس'],
            ['label' => 'تاریخ ثبت'],
            ['label' => 'اولین پاسخ'],
            ['label' => 'زمان حل'],
            ['label' => 'وضعیت SLA'],
        ], $rows];
    }

    private function complaints(Request $request): array
    {
        $q = Complaint::query()->with('customer:id,name', 'request:id,code');
        $this->dateRange($q, $request, 'created_at');

        if ($status = $request->input('status')) {
            $q->where('status', $status);
        }
        if ($severity = $request->input('severity')) {
            $q->where('severity', $severity);
        }

        $rows = $q->latest()->limit(10000)->get()->map(fn (Complaint $c) => [
            Jalali::faDigits((string) $c->code),
            $c->customer?->name ?? '—',
            $c->request?->code ? Jalali::faDigits((string) $c->request->code) : '—',
            $c->subject,
            Fa::of(Fa::SEVERITY, $c->severity),
            Fa::complaintStatus($c->status),
            Fa::of(Fa::COMPLAINT_STATUS, $c->status) === 'رضایت کسب‌شده' ? 'رضایت' : '—',
            $c->root_cause ?: '—',
            $c->action_taken ?: '—',
            Jalali::dateTime($c->created_at),
            Jalali::dateTime($c->sla_due_at),
            Fa::of(Fa::SLA_STATE, $c->sla_state),
        ])->all();

        return ['گزارش شکایات', [
            ['label' => 'کد شکایت'],
            ['label' => 'مشتری'],
            ['label' => 'درخواست مرتبط'],
            ['label' => 'موضوع', 'width' => 36],
            ['label' => 'شدت'],
            ['label' => 'وضعیت'],
            ['label' => 'نتیجه'],
            ['label' => 'علت ریشه‌ای', 'width' => 30],
            ['label' => 'اقدام انجام‌شده', 'width' => 30],
            ['label' => 'تاریخ ثبت'],
            ['label' => 'مهلت SLA'],
            ['label' => 'وضعیت SLA'],
        ], $rows];
    }

    private function calls(Request $request): array
    {
        $q = Call::query();
        $this->dateRange($q, $request, 'started_at');

        if ($status = $request->input('status')) {
            $q->where('status', $status);
        }
        if ($direction = $request->input('direction')) {
            $q->where('direction', $direction);
        }

        $rows = $q->latest('started_at')->limit(10000)->get()->map(fn (Call $c) => [
            $c->call_id,
            Jalali::faDigits((string) $c->phone),
            Fa::of(Fa::DIRECTION, $c->direction),
            $c->customer_name ?: '—',
            Fa::of(Fa::CALL_STATUS, $c->status),
            $c->agent_name ?: '—',
            Jalali::dateTime($c->started_at),
            $c->wait_sec !== null ? Jalali::faDigits((string) $c->wait_sec) : '—',
            $c->duration_sec !== null ? Jalali::faDigits((string) $c->duration_sec) : '—',
            $c->ivr_path ?: '—',
            $c->recording_path ? 'موجود' : 'ندارد',
        ])->all();

        return ['گزارش تماس‌ها', [
            ['label' => 'شناسه تماس'],
            ['label' => 'شماره'],
            ['label' => 'جهت'],
            ['label' => 'مشتری'],
            ['label' => 'وضعیت'],
            ['label' => 'کارشناس'],
            ['label' => 'زمان تماس'],
            ['label' => 'انتظار (ثانیه)'],
            ['label' => 'مدت مکالمه (ثانیه)'],
            ['label' => 'مسیر IVR'],
            ['label' => 'ضبط مکالمه'],
        ], $rows];
    }

    private function customers(Request $request): array
    {
        $q = Customer::query();
        if ($status = $request->input('status')) {
            $q->where('status', $status);
        }
        if ($type = $request->input('type')) {
            $q->where('type', $type);
        }

        $rows = $q->orderBy('code')->limit(10000)->get()->map(fn (Customer $c) => [
            $c->code,
            $c->name,
            Fa::of(Fa::CUSTOMER_TYPE, $c->type),
            Fa::of(Fa::CUSTOMER_STATUS, $c->status),
            Jalali::faDigits((string) $c->phone),
            $c->company ?: '—',
            $c->city ?: '—',
            $c->email ?: '—',
            Jalali::dateTime($c->last_contact_at),
            Jalali::date($c->created_at),
        ])->all();

        return ['گزارش مشتریان', [
            ['label' => 'کد مشتری'],
            ['label' => 'نام'],
            ['label' => 'نوع'],
            ['label' => 'وضعیت'],
            ['label' => 'تلفن'],
            ['label' => 'شرکت'],
            ['label' => 'شهر'],
            ['label' => 'ایمیل'],
            ['label' => 'آخرین تماس'],
            ['label' => 'تاریخ ثبت'],
        ], $rows];
    }

    private function users(): array
    {
        $rows = User::orderBy('name')->get()->map(fn (User $u) => [
            $u->name,
            $u->email,
            Jalali::faDigits((string) ($u->mobile ?? '')),
            Fa::of(Fa::ROLE, $u->role),
            Fa::of(['active' => 'فعال', 'inactive' => 'غیرفعال', 'suspended' => 'معلق'], $u->status),
            $u->twofa_enabled ? 'فعال' : 'غیرفعال',
            Jalali::faDigits((string) count($u->permissions())).' ماژول',
            Jalali::dateTime($u->last_login_at),
        ])->all();

        return ['گزارش کاربران', [
            ['label' => 'نام'],
            ['label' => 'ایمیل'],
            ['label' => 'موبایل'],
            ['label' => 'نقش'],
            ['label' => 'وضعیت'],
            ['label' => 'دو مرحله‌ای'],
            ['label' => 'دسترسی'],
            ['label' => 'آخرین ورود'],
        ], $rows];
    }

    private function audit(Request $request): array
    {
        $q = AuditLog::query();
        $this->dateRange($q, $request, 'created_at');

        if ($action = $request->input('action')) {
            $q->where('action', $action);
        }
        if ($entity = $request->input('entity')) {
            $q->where('entity', $entity);
        }

        $rows = $q->latest('id')->limit(10000)->get()->map(fn (AuditLog $l) => [
            Jalali::dateTime($l->created_at),
            $l->actor_name ?: 'سیستم',
            $l->action,
            $l->entity ?: '—',
            $l->target ?: '—',
            $l->ip ?: '—',
            $l->status === 'success' ? 'موفق' : ($l->status === 'failed' ? 'ناموفق' : ($l->status ?: '—')),
        ])->all();

        return ['گزارش لاگ ممیزی', [
            ['label' => 'زمان'],
            ['label' => 'کاربر'],
            ['label' => 'اقدام'],
            ['label' => 'موجودیت'],
            ['label' => 'هدف', 'width' => 34],
            ['label' => 'آدرس IP'],
            ['label' => 'وضعیت'],
        ], $rows];
    }

    private function surveys(Request $request): array
    {
        $q = SatisfactionSurvey::query();
        $this->dateRange($q, $request, 'created_at');

        $rows = $q->latest()->limit(10000)->get()->map(fn (SatisfactionSurvey $s) => [
            $s->call_id ? Jalali::faDigits((string) $s->call_id) : '—',
            $s->customer?->name ?? '—',
            $s->agent_name ?: '—',
            Jalali::faDigits((string) $s->score).' از ۵',
            Fa::of(Fa::SURVEY_LEVEL, $s->level),
            $s->comment ?: '—',
            Fa::of(Fa::SURVEY_FOLLOWUP, $s->followup_status),
            Jalali::dateTime($s->created_at),
        ])->all();

        return ['گزارش نظرسنجی رضایت', [
            ['label' => 'شناسه تماس'],
            ['label' => 'مشتری'],
            ['label' => 'کارشناس'],
            ['label' => 'امتیاز'],
            ['label' => 'سطح رضایت'],
            ['label' => 'نظر مشتری', 'width' => 34],
            ['label' => 'پیگیری'],
            ['label' => 'تاریخ'],
        ], $rows];
    }

    private function knowledge(): array
    {
        $rows = KnowledgeArticle::orderBy('code')->get()->map(fn (KnowledgeArticle $k) => [
            $k->code,
            $k->category,
            $k->title,
            $k->problem,
            $k->resolution,
            $k->escalation_level,
            Fa::of(Fa::KNOWLEDGE_STATUS, $k->status),
            Jalali::faDigits((string) $k->usage_count),
            $k->owner ?: '—',
            Jalali::date($k->reviewed_at),
        ])->all();

        return ['پایگاه دانش مرکز تماس', [
            ['label' => 'کد'],
            ['label' => 'دسته'],
            ['label' => 'عنوان', 'width' => 34],
            ['label' => 'مشکل', 'width' => 44],
            ['label' => 'راهکار', 'width' => 44],
            ['label' => 'سطح ارجاع'],
            ['label' => 'وضعیت'],
            ['label' => 'تعداد استفاده'],
            ['label' => 'مسئول'],
            ['label' => 'آخرین بازبینی'],
        ], $rows];
    }

    private function outsourcing(): array
    {
        $rows = OutsourcingContract::orderBy('code')->get()->map(fn (OutsourcingContract $o) => [
            $o->code,
            $o->vendor,
            $o->scope,
            Jalali::faDigits((string) $o->sla_hours).' ساعت',
            $o->nda_signed ? 'امضا شده' : 'ناقص',
            $o->sla_signed ? 'امضا شده' : 'در جریان',
            Jalali::date($o->contract_from).' تا '.Jalali::date($o->contract_to),
            Jalali::date($o->last_audit_on),
            Jalali::date($o->next_audit_on),
            $o->score ? Jalali::faDigits((string) $o->score).'٪' : '—',
            $o->status === 'active' ? 'جاری' : 'در حال راه‌اندازی',
        ])->all();

        return ['گزارش برون‌سپاری و نظارت', [
            ['label' => 'کد'],
            ['label' => 'پیمانکار'],
            ['label' => 'دامنهٔ خدمات', 'width' => 30],
            ['label' => 'SLA'],
            ['label' => 'NDA'],
            ['label' => 'SLA قرارداد'],
            ['label' => 'بازهٔ قرارداد'],
            ['label' => 'آخرین نظارت'],
            ['label' => 'نظارت بعدی'],
            ['label' => 'امتیاز'],
            ['label' => 'وضعیت'],
        ], $rows];
    }

    private function aml(): array
    {
        $rows = AmlAssessment::orderBy('id')->get()->map(fn (AmlAssessment $a) => [
            $a->clause,
            $a->item,
            Fa::of(Fa::AML_ANSWER, $a->answer),
            $a->evidence ?: '—',
            $a->owner ?: '—',
            Jalali::date($a->assessed_on),
        ])->all();

        return ['خودارزیابی امنیت و مبارزه با پولشویی', [
            ['label' => 'بند'],
            ['label' => 'کنترل', 'width' => 44],
            ['label' => 'نتیجه'],
            ['label' => 'شاهد', 'width' => 44],
            ['label' => 'مسئول'],
            ['label' => 'تاریخ ارزیابی'],
        ], $rows];
    }

    private function improvements(): array
    {
        $rows = ImprovementAction::orderBy('id')->get()->map(fn (ImprovementAction $i) => [
            $i->clause,
            $i->title,
            $i->source ?: '—',
            $i->owner ?: '—',
            Jalali::date($i->due_on),
            Fa::of(Fa::IMPROVEMENT_STATUS, $i->status),
            $i->result ?: '—',
        ])->all();

        return ['اقدامات اصلاحی و پیشگیرانه', [
            ['label' => 'بند'],
            ['label' => 'عنوان اقدام', 'width' => 40],
            ['label' => 'منبع'],
            ['label' => 'مسئول'],
            ['label' => 'مهلت'],
            ['label' => 'وضعیت'],
            ['label' => 'نتیجه', 'width' => 34],
        ], $rows];
    }

    private function compliance(): array
    {
        $data = app(AdminController::class)->complianceData();
        $rows = array_map(fn (array $c) => [
            $c['clause'],
            $c['title'],
            $this->moduleLabel($c['module']),
            $c['status'] === 'implemented' ? 'پیاده‌سازی‌شده' : ($c['status'] === 'partial' ? 'جزئی' : 'نیازمند اقدام'),
            $c['evidence'] ?? '—',
            Jalali::faDigits((string) ($c['docs'] ?? 0)),
        ], $data['items']);

        return ['نقشهٔ انطباق با الزامات شاپرک', [
            ['label' => 'بند'],
            ['label' => 'عنوان الزام', 'width' => 50],
            ['label' => 'ماژول'],
            ['label' => 'وضعیت'],
            ['label' => 'شاهد پیاده‌سازی', 'width' => 48],
            ['label' => 'مدارک'],
        ], $rows];
    }

    private function ivr(): array
    {
        $rows = \App\Models\IvrMenu::orderBy('menu_key')->get()->map(fn ($m) => [
            Jalali::faDigits((string) $m->menu_key),
            $m->label,
            Fa::of(Fa::IVR_ACTION, $m->action),
            $m->target ?: '—',
            $m->enabled ? 'فعال' : 'غیرفعال',
            Jalali::faDigits((string) $m->hits),
            Jalali::faDigits((string) $m->avg_handle_sec).' ثانیه',
            Jalali::date($m->updated_at),
        ])->all();

        return ['منوی تلفن گویا', [
            ['label' => 'کلید'],
            ['label' => 'عنوان'],
            ['label' => 'اقدام'],
            ['label' => 'مقصد'],
            ['label' => 'وضعیت'],
            ['label' => 'مراجعات'],
            ['label' => 'میانگین پاسخ'],
            ['label' => 'آخرین بروزرسانی'],
        ], $rows];
    }

    private function reports(Request $request): array
    {
        $series = app(ReportController::class)->series($request)->getData(true)['data']['series'] ?? [];
        $rows = array_map(fn ($s) => [
            $s['label'],
            Jalali::faDigits((string) $s['requests']),
            Jalali::faDigits((string) $s['calls']),
            Jalali::faDigits((string) $s['answered']),
            Jalali::faDigits((string) $s['complaints']),
            Jalali::faDigits((string) $s['sla_breached']),
            $s['csat'] ? Jalali::faDigits((string) $s['csat']) : '—',
            $s['avg_response_min'] ? Jalali::faDigits((string) $s['avg_response_min']).' دقیقه' : '—',
        ], $series);

        return ['گزارش دوره‌ای عملکرد مرکز تماس', [
            ['label' => 'دوره'],
            ['label' => 'درخواست'],
            ['label' => 'تماس'],
            ['label' => 'پاسخ داده‌شده'],
            ['label' => 'شکایت'],
            ['label' => 'نقض SLA'],
            ['label' => 'رضایت'],
            ['label' => 'میانگین پاسخ'],
        ], $rows];
    }

    /* ================= نویسنده‌ها ================= */

    private function csv(string $base, array $columns, array $rows): BinaryFileResponse
    {
        $path = tempnam(sys_get_temp_dir(), 'crm-csv-').'.csv';
        $handle = fopen($path, 'w');
        fwrite($handle, "\xEF\xBB\xBF");
        fputcsv($handle, array_map(fn ($c) => $c['label'], $columns));
        foreach ($rows as $row) {
            fputcsv($handle, $row);
        }
        fclose($handle);

        return $this->file($path, $base.'.csv', 'text/csv; charset=UTF-8');
    }

    private function xlsx(string $title, string $base, array $columns, array $rows): BinaryFileResponse
    {
        $path = tempnam(sys_get_temp_dir(), 'crm-xlsx-').'.xlsx';
        (new XlsxWriter($title, $columns, $rows))->save($path);

        return $this->file($path, $base.'.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
    }

    private function pdf(string $title, Request $request, string $base, array $columns, array $rows, string $dataset): BinaryFileResponse
    {
        $path = tempnam(sys_get_temp_dir(), 'crm-pdf-').'.pdf';
        $subtitle = $this->subtitle($request, $dataset, count($rows));

        try {
            (new PdfWriter($title, $subtitle, $columns, $rows))->save($path);
        } catch (\Throwable $e) {
            report($e);
            abort(503, $e->getMessage());
        }

        return $this->file($path, $base.'.pdf', 'application/pdf');
    }

    private function file(string $path, string $name, string $mime): BinaryFileResponse
    {
        return response()->download($path, $name, [
            'Content-Type' => $mime,
            'Cache-Control' => 'no-store',
        ])->deleteFileAfterSend(true);
    }

    /* ================= کمکی ================= */

    private function dateRange($query, Request $request, string $column): void
    {
        if ($from = $request->input('from')) {
            $query->whereDate($column, '>=', $from);
        }
        if ($to = $request->input('to')) {
            $query->whereDate($column, '<=', $to);
        }
    }

    private function subtitle(Request $request, string $dataset, int $count): string
    {
        $parts = ['تعداد ردیف: '.Jalali::faDigits((string) $count)];
        $parts[] = 'تاریخ تهیه: '.Jalali::dateTime(now());
        if ($from = $request->input('from')) {
            $parts[] = 'از: '.Jalali::date(\Illuminate\Support\Carbon::parse($from));
        }
        if ($to = $request->input('to')) {
            $parts[] = 'تا: '.Jalali::date(\Illuminate\Support\Carbon::parse($to));
        }

        return implode('  |  ', $parts);
    }

    private function stamp(): string
    {
        return str_replace('/', '-', Jalali::date(now(), false));
    }

    private function moduleLabel(string $module): string
    {
        return [
            'requests' => 'درخواست‌ها',
            'complaints' => 'شکایات',
            'customers' => 'مشتریان',
            'calls' => 'تماس‌ها',
            'ivr' => 'تلفن گویا',
            'surveys' => 'نظرسنجی',
            'reports' => 'گزارش‌ها',
            'kpi' => 'شاخص‌ها',
            'knowledge' => 'پایگاه دانش',
            'workforce' => 'منابع انسانی',
            'outsourcing' => 'برون‌سپاری',
            'users' => 'کاربران',
            'audit' => 'لاگ ممیزی',
            'settings' => 'تنظیمات',
            'compliance' => 'انطباق',
            'retention' => 'نگهداری سوابق',
        ][$module] ?? '—';
    }
}
