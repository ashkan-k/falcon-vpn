<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\AmlAssessment;
use App\Models\AppSetting;
use App\Models\AuditLog;
use App\Models\ImprovementAction;
use App\Models\Notification;
use App\Models\RetentionPolicy;
use App\Models\User;
use App\Services\Audit\AuditLogger;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;

class AdminController extends Controller
{
    use ApiResponse;

    /* ================= users & RBAC ================= */

    public function users(): JsonResponse
    {
        return $this->ok(['items' => User::orderBy('id')->get()->map(fn ($u) => [
            'id' => $u->id,
            'name' => $u->name,
            'email' => $u->email,
            'mobile' => $u->mobile,
            'role' => $u->role,
            'status' => $u->status,
            'twofa' => (bool) $u->twofa_enabled,
            'last_login_at' => $u->last_login_at,
            'permissions' => $u->permissions(),
            'custom_perms' => $u->hasCustomPermissions(),
            'role_permissions' => $u->rolePermissions(),
            'hue' => ($u->id * 47) % 360,
        ])]);
    }

    public function storeUser(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'name' => ['required', 'string', 'max:100'],
            'email' => ['required', 'email', 'unique:users,email'],
            'password' => ['required', 'string', 'min:8'],
            'mobile' => ['nullable', 'string', 'max:20'],
            'role' => ['required', 'string', 'max:40'],
        ]);
        $data['password'] = Hash::make($data['password']);
        $data['status'] = 'active';

        $user = User::create($data);
        $audit->log('ایجاد کاربر', 'کاربر', $user->email, $request);

        return $this->ok($user, 201);
    }

    public function updateUser(Request $request, int $id, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'name' => ['sometimes', 'string', 'max:100'],
            'role' => ['sometimes', 'string', 'max:40'],
            'status' => ['sometimes', 'string', 'max:20'],
            'mobile' => ['sometimes', 'nullable', 'string', 'max:20'],
            'twofa_enabled' => ['sometimes', 'boolean'],
            'permissions' => ['sometimes', 'nullable', 'array'],
            'permissions.*' => ['string', 'in:'.implode(',', User::MODULES)],
        ]);

        $user = User::findOrFail($id);
        $perms = $request->input('permissions');
        unset($data['permissions']);

        $user->update($data);

        if ($request->has('permissions')) {
            // نقش «مدیر ارشد» همیشه دسترسی کامل دارد و قابل محدودسازی نیست
            if ($user->role === 'super_admin') {
                $user->permission_overrides = null;
            } else {
                $user->permission_overrides = $perms === null ? null : array_values(array_unique($perms));
            }
            $user->save();

            $audit->log(
                'تغییر ماتریس دسترسی',
                'کاربر',
                $user->email,
                $request,
                ['permissions' => $user->permissions()]
            );
        }

        $audit->log('ویرایش کاربر', 'کاربر', $user->email, $request, $data);

        return $this->ok([
            'id' => $user->id,
            'permissions' => $user->permissions(),
            'custom_perms' => $user->hasCustomPermissions(),
        ]);
    }

    /* ================= audit log ================= */

    public function auditLogs(Request $request): JsonResponse
    {
        $q = AuditLog::query();
        if ($action = $request->input('action')) {
            $q->where('action', 'like', "%{$action}%");
        }
        if ($status = $request->input('status')) {
            $q->where('status', $status);
        }
        if ($from = $request->input('from')) {
            $q->whereDate('created_at', '>=', $from);
        }
        if ($to = $request->input('to')) {
            $q->whereDate('created_at', '<=', $to);
        }

        return $this->ok(['items' => $q->latest('created_at')->limit(300)->get()]);
    }

    /* ================= settings & retention ================= */

    public function settings(): JsonResponse
    {
        return $this->ok(['items' => AppSetting::orderBy('id')->get()]);
    }

    public function updateSetting(Request $request, string $key, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate(['value' => ['required', 'string', 'max:500']]);
        $setting = AppSetting::where('key', $key)->firstOrFail();
        $old = $setting->value;
        $setting->update(['value' => $data['value']]);
        $audit->log('تغییر تنظیمات', 'تنظیمات', $key, $request, ['from' => $old, 'to' => $data['value']]);

        return $this->ok($setting);
    }

    public function retention(): JsonResponse
    {
        return $this->ok(['items' => RetentionPolicy::orderBy('id')->get()]);
    }

    /* ================= compliance mapping ================= */

    /**
     * نقشه انطباق کامل مستند «الزامات مرکز تماس» شاپرک — ۳۰ بند (ردیف ۱ تا ۳۰).
     * شماره بندها عیناً مطابق ستون «شماره کنترل» مستند ثبت شده است.
     */
    public function compliance(): JsonResponse
    {
        return $this->ok($this->complianceData());
    }

    /** دادهٔ نقشهٔ انطباق — مشترک بین صفحه و خروجی اکسل/PDF */
    public function complianceData(): array
    {
        $items = [
            ['clause' => '۵-۱-۱', 'title' => 'اطمینان از اجرای کامل فرآیند ثبت، پیگیری و حل مشکلات مشتریان تا حصول نتیجه نهایی', 'module' => 'requests', 'status' => 'implemented', 'evidence' => 'گردش کار درخواست‌ها، تاریخچه تغییرات، وضعیت حل‌شده/بسته‌شده و پایش SLA'],
            ['clause' => '۵-۱-۲', 'title' => 'ضبط تمامی مکالمات کارشناسان مرکز تماس و نگهداری حداقل یک‌سالهٔ آن‌ها', 'module' => 'calls', 'status' => 'partial', 'evidence' => 'دریافت خودکار فایل ضبط از مرکز تماس نواتل در پایان هر مکالمه، ذخیرهٔ امن و مهلت نگهداری یک‌سالهٔ قابل پایش'],
            ['clause' => '۵-۱-۳', 'title' => 'مستند کانال‌های ارتباطی با مشتریان و فلوچارت ارائهٔ خدمات از برقراری تماس تا رفع مشکل', 'module' => 'knowledge', 'status' => 'implemented', 'evidence' => 'کاتالوگ ۶ کانال ارتباطی با SLA، ساعت دسترسی و مسئول هر کانال'],
            ['clause' => '۵-۱-۴', 'title' => 'نگهداری سوابق درخواست‌ها و خدمات ارائه‌شده به تفکیک نوع، حداقل دو سال در سامانه CRM', 'module' => 'requests', 'status' => 'implemented', 'evidence' => 'سیاست نگهداری ۲۴ ماهه، فیلتر بازهٔ تاریخ و خروجی اکسل/PDF/CSV'],
            ['clause' => '۵-۱-۵', 'title' => 'پاسخگویی و رفع مشکلات مشتریان در مهلت کمتر از ۲۴ ساعت و نظارت بر اجرای آن', 'module' => 'complaints', 'status' => 'implemented', 'evidence' => 'SLA پاسخ اولیه و حل نهایی، وضعیت نقض SLA و مسیر ارجاع به سطح بالاتر'],
            ['clause' => '۵-۱-۶', 'title' => 'گزارش درخواست‌های بی‌پاسخ پس از مهلت، تحلیل و ارجاع به بالاترین سطح اجرایی و نگهداری یک‌ساله', 'module' => 'reports', 'status' => 'implemented', 'evidence' => 'گزارش‌های دوره‌ای، شاخص نقض SLA و اقدامات اصلاحی ثبت‌شده'],
            ['clause' => '۵-۱-۷', 'title' => 'پایگاه دانش مرکز تماس شامل دسته‌بندی درخواست‌ها، نحوهٔ ارجاع، پاسخگویی، پیگیری و راهکار رفع مشکل', 'module' => 'knowledge', 'status' => 'implemented', 'evidence' => 'پایگاه دانش ۱۰ مقاله‌ای با دسته‌بندی، سطح ارجاع، کلیدواژه و شمارش استفاده'],
            ['clause' => '۵-۱-۸', 'title' => 'رویهٔ رسیدگی به شکایات و پیگیری تا حصول نتیجه و کسب رضایت مشتری با نگهداری یک‌ساله', 'module' => 'complaints', 'status' => 'implemented', 'evidence' => 'چرخهٔ شکایت از ثبت تا رضایت، پیگیری‌ها و ثبت نتیجهٔ نهایی'],
            ['clause' => '۵-۱-۹', 'title' => 'رعایت الزامات مبارزه با پولشویی، امنیت داده و تراکنش و عدم افشای اطلاعات به تماس‌گیرندگان', 'module' => 'outsourcing', 'status' => 'partial', 'evidence' => 'چک‌لیست خودارزیابی ۸ موردی؛ دو مورد نیازمند گزارش رسمی بیرونی (تست نفوذ و مانور تداوم خدمت)'],
            ['clause' => '۵-۱-۱۰', 'title' => 'ثبت تماس مشتریان در خصوص مغایرت‌ها و اعلام نتیجهٔ مغایرت‌گیری به مشتری', 'module' => 'complaints', 'status' => 'implemented', 'evidence' => 'ثبت مغایرت با موضوع مشخص، گردش کار پیگیری و ثبت نتیجه برای اعلام به مشتری'],
            ['clause' => '۵-۲-۱', 'title' => 'تهیه و بروزرسانی ماهانهٔ شیفت کاری ۷×۲۴ برای کارشناسان و نیروهای جایگزین', 'module' => 'workforce', 'status' => 'implemented', 'evidence' => '۶ شیفت پوشش‌دهندهٔ ۲۴ ساعت و ۷ روز هفته با نیروی جایگزین و سرپرست'],
            ['clause' => '۵-۲-۲', 'title' => 'مستند شرح وظایف پرسنل مرکز تماس و بروزرسانی دوره‌ای آن', 'module' => 'workforce', 'status' => 'implemented', 'evidence' => '۵ شرح وظیفه با تاریخ بروزرسانی و مسئولیت‌های مشخص'],
            ['clause' => '۵-۲-۳', 'title' => 'مستند سطوح دسترسی پرسنل به سامانه‌ها، گزارش‌ها و داده‌های مرکز تماس', 'module' => 'workforce', 'status' => 'implemented', 'evidence' => 'سطح دسترسی هر نقش در شرح وظایف + ماتریس RBAC ماژول‌محور'],
            ['clause' => '۵-۲-۴', 'title' => 'دوره‌های آموزشی و مستندات آن شامل ثبت درخواست، پاسخگویی، رویه‌های مالی و پشتیبانی فنی با بروزرسانی سالانه', 'module' => 'workforce', 'status' => 'implemented', 'evidence' => '۵ دورهٔ آموزشی با سرفصل، تاریخ برگزاری و تاریخ بروزرسانی بعدی'],
            ['clause' => '۵-۲-۵', 'title' => 'ارزیابی اثربخشی آموزش‌ها حداقل هر ۶ ماه و نگهداری سوابق یک‌ساله', 'module' => 'workforce', 'status' => 'implemented', 'evidence' => 'امتیاز اثربخشی هر دوره و تاریخ ارزیابی بعدی'],
            ['clause' => '۵-۳-۱', 'title' => 'سنجش رضایت مشتریان از کارشناسان مرکز تماس و نگهداری سوابق یک‌ساله', 'module' => 'surveys', 'status' => 'implemented', 'evidence' => 'نظرسنجی پایان تماس با امتیاز ۱ تا ۵ و تفکیک بر حسب کارشناس'],
            ['clause' => '۵-۳-۲', 'title' => 'فرآیند سیستمی مدیریت دانش مرکز تماس شامل علل بروز مشکل و راهکارهای رفع آن', 'module' => 'knowledge', 'status' => 'implemented', 'evidence' => 'مقاله‌های پایگاه دانش با فیلد مشکل، راهکار و سطح ارجاع'],
            ['clause' => '۵-۳-۳', 'title' => 'اقدامات اصلاحی و پیشگیرانه برای کاهش نرخ تماس‌های از دست رفته و میانگین زمان پاسخ با نگهداری یک‌ساله', 'module' => 'knowledge', 'status' => 'implemented', 'evidence' => 'فهرست اقدامات اصلاحی با مسئول، مهلت، وضعیت و نتیجه'],
            ['clause' => '۶-۱', 'title' => 'تلفن گویا با دسته‌بندی مناسب به منظور سنجش رضایت مشتریان', 'module' => 'ivr', 'status' => 'implemented', 'evidence' => 'منوی ۸ گزینه‌ای دسته‌بندی‌شده با کلید ۸ «نظرسنجی رضایت» و آمار استفادهٔ هر گزینه'],
            ['clause' => '۶-۲', 'title' => 'تعریف و راه‌اندازی گزینهٔ اختصاصی ثبت شکایت در تلفن گویا', 'module' => 'ivr', 'status' => 'implemented', 'evidence' => 'کلید ۳ «ثبت شکایت» با ایجاد هم‌زمان درخواست و پروندهٔ شکایت در CRM'],
            ['clause' => '۶-۳', 'title' => 'سامانه CRM برای ثبت و پیگیری درخواست‌ها، تعیین مسئول پاسخ و ارجاع به سطح بالاتر در صورت عدم رفع در مهلت', 'module' => 'requests', 'status' => 'implemented', 'evidence' => 'تخصیص کارشناس، وضعیت ارجاع‌شده و پیگیری توسط مدیر'],
            ['clause' => '۶-۴', 'title' => 'گزارش‌های مدیریت صف، درخواست‌ها، تماس‌های بی‌پاسخ، زمان پاسخ و رفع، رضایت، عملکرد و شکایات با دادهٔ یک سال اخیر', 'module' => 'reports', 'status' => 'implemented', 'evidence' => 'گزارش‌های دوره‌ای سال/ماه/هفته/روز/ساعت و خروجی اکسل/PDF/CSV'],
            ['clause' => '۶-۵', 'title' => 'تحلیل ماهانهٔ گزارش‌های صف برای بهینه‌سازی فرآیند و افزایش رضایت با ثبت اقدامات و نگهداری یک‌ساله', 'module' => 'knowledge', 'status' => 'implemented', 'evidence' => 'اقدامات اصلاحی ماهانه با منبع گزارش، مسئول و نتیجه'],
            ['clause' => '۶-۶', 'title' => 'تجهیز مرکز تماس به‌گونه‌ای که مدت انتظار در صف به حداقل زمان ممکن کاهش یابد', 'module' => 'reports', 'status' => 'implemented', 'evidence' => 'شاخص زمان انتظار، نرخ تماس از دست رفته و اقدامات بهبود'],
            ['clause' => '۶-۷', 'title' => 'ثبت و سنجش رضایت مشتریان از کارشناسان در پایان هر تماس و پیگیری عدم رضایت', 'module' => 'surveys', 'status' => 'implemented', 'evidence' => 'نظرسنجی متصل به تماس و کارشناس + وضعیت پیگیری نارضایتی'],
            ['clause' => '۷-۱', 'title' => 'مسئولیت مرکز تماس و سامانه CRM برون‌سپاری‌شده بر عهدهٔ شرکت پرداخت‌یار', 'module' => 'outsourcing', 'status' => 'implemented', 'evidence' => 'ثبت دامنهٔ برون‌سپاری و مسئولیت شرکت در قراردادها'],
            ['clause' => '۷-۲', 'title' => 'رعایت تمامی الزامات مستند حاضر توسط پیمانکار مرکز تماس', 'module' => 'outsourcing', 'status' => 'implemented', 'evidence' => 'الزامات قراردادی و ارزیابی انطباق پیمانکار'],
            ['clause' => '۷-۳', 'title' => 'انعقاد قرارداد رازداری و توافق‌نامهٔ سطح خدمت پیش از برون‌سپاری', 'module' => 'outsourcing', 'status' => 'partial', 'evidence' => 'وضعیت امضای NDA و SLA در سامانه ثبت می‌شود؛ نسخهٔ امضاشده بیرون سامانه نگهداری می‌شود'],
            ['clause' => '۷-۴', 'title' => 'نظارت، ارزیابی و گزارش‌دهی مرکز تماس برون‌سپاری‌شده حداقل دو بار در سال و نگهداری دو سالهٔ سوابق', 'module' => 'outsourcing', 'status' => 'implemented', 'evidence' => 'تاریخ آخرین و بعدی نظارت، امتیاز ارزیابی و صورت‌جلسه'],
            ['clause' => '۷-۵', 'title' => 'مسئولیت نهایی شرکت پرداخت‌یار در صورت شناسایی مغایرت توسط شاپرک', 'module' => 'outsourcing', 'status' => 'implemented', 'evidence' => 'ثبت مسئولیت نهایی در قرارداد و مسیر پاسخگویی به شاپرک'],
        ];

        $docCounts = \App\Models\ClauseEvidence::query()
            ->selectRaw('clause, count(*) as c')
            ->groupBy('clause')
            ->pluck('c', 'clause');

        foreach ($items as $i => &$item) {
            $item['id'] = $i + 1;
            $item['docs'] = (int) ($docCounts[$item['clause']] ?? 0);

            // بند ۵-۱-۲: با فعال بودن اتصال نواتل، ضبط مکالمه و نگهداری یک‌ساله به‌صورت سیستمی انجام می‌شود
            if ($item['clause'] === '۵-۱-۲') {
                $novatel = app(\App\Services\Novatel\NovatelSettings::class);
                $item['provider'] = $novatel->enabled() ? 'نواتل' : 'ثبت دستی';
                if ($novatel->enabled() && $novatel->tenant() !== '') {
                    $item['status'] = 'implemented';
                }
            }
            // بندهایي که شاهد آن‌ها سند رسمی بیرونی است: تا زمان بارگذاری سند «نیازمند تکمیل» و پس از آن «پیاده‌شده»
            if (in_array($item['clause'], ['۵-۱-۹', '۷-۳'], true)) {
                $item['needs_doc'] = true;
                if ($item['docs'] > 0 && $item['status'] === 'partial') {
                    $item['status'] = 'implemented';
                    $item['doc_unlocked'] = true;
                }
            }
        }
        unset($item);

        $statuses = collect($items)->countBy('status');

        return [
            'items' => $items,
            'summary' => [
                'total' => count($items),
                'implemented' => (int) ($statuses['implemented'] ?? 0),
                'partial' => (int) ($statuses['partial'] ?? 0),
                'docs' => (int) $docCounts->sum(),
                'clauses_with_docs' => $docCounts->count(),
            ],
        ];
    }

    /* ================= notifications ================= */

    public function notifications(): JsonResponse
    {
        $items = Notification::latest()->limit(50)->get();

        return $this->ok([
            'items' => $items,
            'unread' => $items->where('is_read', false)->count(),
        ]);
    }

    public function markAllNotificationsRead(): JsonResponse
    {
        Notification::where('is_read', false)->update(['is_read' => true]);

        return $this->ok(['message' => 'همه اعلان‌ها خوانده شدند.']);
    }
}
