<?php

namespace Database\Seeders;

use App\Models\AppSetting;
use App\Models\AuditLog;
use App\Models\Call;
use App\Models\Complaint;
use App\Models\ComplaintFollowup;
use App\Models\CrmRequest;
use App\Models\Customer;
use App\Models\IvrMenu;
use App\Models\KpiSnapshot;
use App\Models\Notification;
use App\Models\RequestHistory;
use App\Models\RequestMessage;
use App\Models\RetentionPolicy;
use App\Models\SatisfactionSurvey;
use App\Models\SlaPolicy;
use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;

class DatabaseSeeder extends Seeder
{
    private const FIRST = ['سارا', 'امیر', 'نگار', 'بابک', 'شیرین', 'کاوه', 'لیلا', 'آرش', 'مریم', 'پویا', 'هانیه', 'رامین', 'الناز', 'متین', 'زهرا', 'دانیال'];
    private const LAST = ['محمدی', 'احمدی', 'رضایی', 'کریمی', 'حسینی', 'نوری', 'صادقی', 'موسوی', 'جعفری', 'شریفی', 'توکلی', 'عبادی', 'کاظمی', 'یوسفی'];
    private const PREFIX = ['دیجی', 'اسنپ', 'رایان', 'فراز', 'آریا', 'مهر', 'پارس', 'نوین', 'سینا', 'کامیاب', 'ترین', 'پیشرو'];
    private const SUFFIX = ['کالا', 'فود', 'هاست', 'بورس', 'تک', 'پردازش', 'سیستم', 'گروه', 'سرویس', 'مارکت', 'لاب', 'نت'];
    private const CITIES = ['تهران', 'مشهد', 'اصفهان', 'شیراز', 'تبریز', 'کرج', 'قم', 'اهواز'];
    private const AGENTS = ['پویا توکلی', 'سارا محمدی', 'امیر احمدی', 'نگار رضایی', 'بابک کریمی', 'لیلا نوری', 'هانیه صادقی', 'رامین موسوی'];
    private const TYPES = ['complaint', 'inquiry', 'support', 'settlement', 'gateway', 'kyc', 'limit', 'refund', 'other'];
    private const STATUSES = ['new', 'open', 'in_progress', 'pending_customer', 'escalated', 'resolved', 'resolved', 'closed', 'reopened'];
    private const CHANNELS = ['phone', 'ivr', 'email', 'portal', 'chat', 'sms'];
    private const PRIORITIES = ['low', 'normal', 'normal', 'high', 'high', 'urgent'];

    private const SUBJECTS = [
        'complaint' => ['عدم واریز تسویه روزانه', 'مغایرت کارمزد فاکتور', 'پاسخگویی نامناسب اپراتور', 'مسدود شدن ناگهانی درگاه', 'دریافت مبلغ اشتباه'],
        'inquiry' => ['استعلام وضعیت درخواست', 'سوال درباره تعرفه کارمزد', 'نحوه اتصال API', 'وضعیت احراز هویت'],
        'support' => ['خطای ۴۰۲ هنگام پرداخت', 'عدم نمایش تراکنش در پنل', 'مشکل Webhook', 'خطای لینک پرداخت'],
        'settlement' => ['درخواست تسویه فوری', 'تغییر شماره شبای تسویه', 'تاخیر در سیکل پایا'],
        'gateway' => ['درخواست فعالسازی درگاه دوم', 'افزودن دامین جدید', 'غیرفعالسازی درگاه قدیم'],
        'kyc' => ['بارگذاری مدارک حقوقی', 'تایید احراز هویت', 'تکمیل اطلاعات نماینده'],
        'limit' => ['درخواست افزایش سقف روزانه', 'کاهش سقف تراکنش'],
        'refund' => ['بازپرداخت تراکنش موفق', 'اصلاح مبلغ بازپرداخت'],
        'other' => ['درخواست صورتحساب', 'تغییر اطلاعات تماس'],
    ];

    public function run(): void
    {
        mt_srand(1404);

        $users = $this->seedUsers();
        $customers = $this->seedCustomers($users);
        [$requests] = $this->seedRequests($customers, $users);
        $calls = $this->seedCalls($customers, $users, $requests);
        $this->seedSurveys($calls);
        $this->seedIvr();
        $this->seedSla();
        $this->seedKpis();
        $this->seedAudit($users);
        $this->seedRetention();
        $this->seedSettings();
        $this->seedNotifications();
        $this->call(CallCenterOpsSeeder::class);
    }

    private function pick(array $arr): mixed
    {
        return $arr[mt_rand(0, count($arr) - 1)];
    }

    private function seedUsers(): array
    {
        $rows = [
            ['متین جعفری', 'm.jafari@finopal.ir', 'super_admin', 'active', 1],
            ['شیرین حسینی', 's.hosseini@finopal.ir', 'crm_manager', 'active', 1],
            ['پویا توکلی', 'p.tavakoli@finopal.ir', 'supervisor', 'active', 1],
            ['سارا محمدی', 's.mohammadi@finopal.ir', 'agent', 'active', 0],
            ['امیر احمدی', 'a.ahmadi@finopal.ir', 'agent', 'active', 0],
            ['نگار رضایی', 'n.rezaei@finopal.ir', 'agent', 'active', 0],
            ['الناز کاظمی', 'e.kazemi@finopal.ir', 'qa', 'active', 1],
            ['دانیال یوسفی', 'd.yousefi@finopal.ir', 'auditor', 'inactive', 1],
        ];

        $out = [];
        foreach ($rows as $i => [$name, $email, $role, $status, $twofa]) {
            $out[] = User::create([
                'name' => $name,
                'email' => $email,
                'password' => Hash::make('secret123'),
                'mobile' => '0912100'.str_pad((string) (2001 + $i), 4, '0', STR_PAD_LEFT),
                'role' => $role,
                'status' => $status,
                'twofa_enabled' => (bool) $twofa,
                'last_login_at' => now()->subHours($i * 3)->subMinutes(mt_rand(1, 50)),
            ]);
        }

        return $out;
    }

    private function seedCustomers(array $users): array
    {
        $out = [];
        for ($i = 0; $i < 24; $i++) {
            $legal = mt_rand(0, 100) < 68;
            $name = $legal
                ? self::PREFIX[array_rand(self::PREFIX)].' '.self::SUFFIX[array_rand(self::SUFFIX)]
                : self::FIRST[array_rand(self::FIRST)].' '.self::LAST[array_rand(self::LAST)];
            $statuses = ['active', 'active', 'active', 'active', 'inactive', 'blocked', 'prospect'];

            $out[] = Customer::create([
                'code' => 'C-'.(10240 + $i),
                'name' => $name,
                'type' => $legal ? 'merchant' : 'individual',
                'status' => $this->pick($statuses),
                'phone' => '0912'.mt_rand(1000000, 9999999),
                'email' => 'customer'.($i + 1).'@example.ir',
                'national_id' => (string) mt_rand(1000000000, 9999999999),
                'company' => $legal ? $name : null,
                'city' => $this->pick(self::CITIES),
                'address' => $this->pick(self::CITIES).'، خیابان '.$this->pick(['آزادی', 'انقلاب', 'ولیعصر', 'شریعتی', 'امام خمینی']).'، پلاک '.mt_rand(1, 240),
                'owner_id' => $users[mt_rand(2, 7)]->id,
                'tags' => [$this->pick(['پرداخت‌یار', 'درگاه آنلاین', 'تسویه روزانه', 'خیریه', 'فروشگاهی']), $this->pick(['VIP', 'عادی', 'نیازمند پیگیری'])],
                'lifetime_value' => mt_rand(80, 9800) * 1_000_000,
                'last_contact_at' => now()->subDays(mt_rand(0, 40))->setTime(mt_rand(8, 19), mt_rand(0, 59)),
                'created_at' => now()->subDays(mt_rand(70, 700)),
            ]);
        }

        return $out;
    }

    private function seedRequests(array $customers, array $users): array
    {
        $requests = [];

        for ($i = 0; $i < 48; $i++) {
            $type = $i < 16 ? 'complaint' : $this->pick(self::TYPES);
            /** @var Customer $customer */
            $customer = $this->pick($customers);
            $daysAgo = mt_rand(0, 55);
            $status = $this->pick(self::STATUSES);
            $created = now()->subDays($daysAgo)->setTime(mt_rand(7, 21), mt_rand(0, 59));
            $hasResponse = mt_rand(0, 100) < 86;
            $firstResponse = $hasResponse ? (clone $created)->addMinutes(mt_rand(4, 180)) : null;
            $resolved = in_array($status, ['resolved', 'closed'], true)
                ? (clone $created)->addHours(mt_rand(2, 72))
                : null;
            $assignee = $users[mt_rand(2, 7)];
            $slaState = in_array($status, ['escalated', 'reopened'], true) || mt_rand(0, 100) < 8
                ? 'breached'
                : (mt_rand(0, 100) < 22 ? 'at_risk' : 'on_time');

            $request = CrmRequest::create([
                'code' => 'REQ-'.(2480 + $i),
                'customer_id' => $customer->id,
                'type' => $type,
                'subject' => $this->pick(self::SUBJECTS[$type] ?? self::SUBJECTS['other']),
                'description' => "درخواست ثبت‌شده توسط {$customer->name}. مشتری اعلام نموده است که موضوع مربوطه نیاز به بررسی فوری توسط تیم مرکز تماس فینوپال میباشد.",
                'channel' => $this->pick(self::CHANNELS),
                'priority' => $this->pick(self::PRIORITIES),
                'status' => $status,
                'assignee_id' => $assignee->id,
                'first_response_at' => $firstResponse,
                'resolved_at' => $resolved,
                'sla_due_at' => now()->addMinutes(mt_rand(-2600, 2400)),
                'sla_state' => $slaState,
                'satisfaction_score' => $resolved ? mt_rand(2, 5) : null,
                'escalated' => $status === 'escalated',
                'tags' => [$this->pick(['مالی', 'فنی', 'احراز هویت', 'عملیات'])],
                'created_at' => $created,
                'updated_at' => (clone $created)->addHours(mt_rand(1, 48)),
            ]);
            $requests[] = $request;

            RequestHistory::create([
                'request_id' => $request->id,
                'actor_name' => 'سیستم',
                'action' => 'ایجاد درخواست',
                'to_value' => 'new',
                'created_at' => $created,
            ]);

            $messageCount = max(2, min(mt_rand(2, 9), 7));
            RequestMessage::create([
                'request_id' => $request->id,
                'actor_type' => 'customer',
                'actor_name' => $customer->name,
                'body' => "سلام، {$request->subject} را ثبت میکنم. لطفاً بررسی و نتیجه را اعلام فرمایید.",
                'created_at' => $created,
            ]);

            if ($firstResponse) {
                RequestMessage::create([
                    'request_id' => $request->id,
                    'actor_type' => 'system',
                    'actor_name' => 'سیستم',
                    'body' => "درخواست {$request->code} ثبت و به صف «".($type === 'complaint' ? 'شکایات' : 'پشتیبانی')."» ارجاع شد.",
                    'created_at' => $created,
                ]);
                RequestMessage::create([
                    'request_id' => $request->id,
                    'actor_type' => 'agent',
                    'actor_name' => $assignee->name,
                    'body' => 'با سلام و احترام، درخواست شما دریافت شد. پرونده را بررسی نموده و حداکثر تا ۲۴ ساعت آینده نتیجه را اطلاعرسانی مینماییم.',
                    'created_at' => $firstResponse,
                ]);
                RequestHistory::create([
                    'request_id' => $request->id,
                    'actor_name' => $assignee->name,
                    'action' => 'پاسخ اولیه',
                    'to_value' => 'in_progress',
                    'created_at' => $firstResponse,
                ]);
            }

            for ($j = 3; $j < $messageCount; $j++) {
                $customerTurn = $j % 2 === 1;
                RequestMessage::create([
                    'request_id' => $request->id,
                    'actor_type' => $customerTurn ? 'customer' : 'agent',
                    'actor_name' => $customerTurn ? $customer->name : $assignee->name,
                    'body' => $customerTurn
                        ? 'ممنون از پیگیری. آیا اقدام دیگری لازم است که انجام دهم؟'
                        : 'پرونده شما در حال بررسی توسط واحد مربوطه است. به محض دریافت نتیجه، از طریق همین سامانه و پیامک به اطلاع شما میرسانیم.',
                    'created_at' => now()->subDays(mt_rand(0, 20))->setTime(mt_rand(8, 20), mt_rand(0, 59)),
                ]);
            }

            if (in_array($status, ['resolved', 'closed'], true)) {
                RequestMessage::create([
                    'request_id' => $request->id,
                    'actor_type' => 'agent',
                    'actor_name' => $assignee->name,
                    'body' => 'موضوع بررسی و حل گردید. از حسن همکاری شما متشکریم. در صورت نیاز مجدداً میتوانید تیکت جدیدی ثبت نمایید.',
                    'created_at' => $resolved,
                ]);
                RequestHistory::create([
                    'request_id' => $request->id,
                    'actor_name' => $assignee->name,
                    'action' => 'تغییر وضعیت',
                    'from_value' => 'in_progress',
                    'to_value' => $status,
                    'created_at' => $resolved,
                ]);
            }

            if ($type === 'complaint') {
                $satisfied = mt_rand(0, 100) < 55;
                $complaint = Complaint::create([
                    'code' => 'CMP-'.str_pad((string) (301 + count($requests)), 4, '0', STR_PAD_LEFT),
                    'request_id' => $request->id,
                    'customer_id' => $customer->id,
                    'subject' => $request->subject,
                    'description' => $request->description,
                    'severity' => $this->pick(['low', 'medium', 'high', 'high', 'critical']),
                    'status' => $this->pick(['registered', 'investigating', 'investigating', 'action_taken', 'awaiting_customer', 'satisfied', 'satisfied', 'unsatisfied', 'closed']),
                    'root_cause' => $this->pick(['تاخیر در سیکل تسویه', 'خطای محاسبه کارمزد', 'ضعف ارتباطی اپراتور', 'نقص مستندات احراز هویت', 'مشکل درگاه PSP']),
                    'action_taken' => $this->pick(['ارجاع به تیم مالی', 'تماس تلفنی و توضیح وضعیت', 'اصلاح دستی کارمزد', 'بازارسال تسویه', 'آموزش مجدد اپراتور']),
                    'resolution_note' => $satisfied ? 'مشکل رفع گردید و مشتری از نتیجه اقدام ابراز رضایت نمود.' : null,
                    'satisfied' => $satisfied,
                    'owner_id' => $assignee->id,
                    'sla_due_at' => $request->sla_due_at,
                    'sla_state' => $slaState,
                    'created_at' => $created,
                    'updated_at' => $request->updated_at,
                ]);

                for ($f = 0; $f < mt_rand(0, 4); $f++) {
                    ComplaintFollowup::create([
                        'complaint_id' => $complaint->id,
                        'actor_name' => $this->pick(self::AGENTS),
                        'action' => $this->pick(['تماس تلفنی', 'ارجاع به واحد مالی', 'ثبت یادداشت', 'دریافت مستندات']),
                        'note' => 'اقدام پیگیری ثبت و در پرونده مشتری ذخیره گردید.',
                        'created_at' => now()->subDays(mt_rand(0, 15)),
                    ]);
                }
            }
        }

        return [$requests];
    }

    private function seedCalls(array $customers, array $users, array $requests): array
    {
        $out = [];
        $ivrLabels = ['1' => 'پشتیبانی فنی', '2' => 'امور مالی', '3' => 'ثبت شکایت', '4' => 'درگاه جدید', '5' => 'احراز هویت', '0' => 'اپراتور', '9' => 'تکرار منو'];
        $statuses = ['answered', 'answered', 'answered', 'answered', 'abandoned', 'missed', 'busy', 'voicemail'];

        for ($i = 0; $i < 64; $i++) {
            /** @var Customer $customer */
            $customer = $this->pick($customers);
            $status = $this->pick($statuses);
            $ivrKey = $this->pick(array_keys($ivrLabels));
            $agent = $users[mt_rand(2, 7)];
            $started = now()->subDays(mt_rand(0, 30))->setTime(mt_rand(7, 22), mt_rand(0, 59));
            // هرگز در آینده ثبت نشود تا تماس‌های جدید همیشه بالای فهرست باشند
            if ($started->isFuture()) {
                $started->subDay();
            }
            $duration = $status === 'answered' ? mt_rand(25, 980) : 0;
            $req = mt_rand(0, 100) < 50 ? $this->pick($requests) : null;

            $out[] = Call::create([
                'call_id' => 'CALL-'.(90210 + $i),
                'customer_id' => $customer->id,
                'phone' => $customer->phone,
                'direction' => $this->pick(['inbound', 'inbound', 'inbound', 'outbound']),
                'ivr_key' => $ivrKey,
                'ivr_path' => 'منو اصلی → '.$ivrLabels[$ivrKey],
                'status' => $status,
                'agent_id' => $status === 'answered' ? $agent->id : null,
                'started_at' => $started,
                'answered_at' => $status === 'answered' ? (clone $started)->addSeconds(mt_rand(2, 180)) : null,
                'ended_at' => (clone $started)->addSeconds($duration),
                'duration_sec' => $duration,
                'wait_sec' => mt_rand(2, 180),
                'recording_path' => $status === 'answered' ? 'calls/call-'.(90210 + $i).'.mp3' : null,
                'request_id' => $req?->id,
                'csat_score' => $status === 'answered' && mt_rand(0, 100) < 62 ? mt_rand(1, 5) : null,
                'notes' => $status === 'answered' ? $this->pick(['پاسخگویی انجام شد', 'ارجاع به واحد مالی', 'راهنمایی در خصوص اتصال API', 'ثبت درخواست جدید']) : null,
            ]);
        }

        return $out;
    }

    private function seedSurveys(array $calls): void
    {
        foreach ($calls as $call) {
            if ($call->csat_score === null) {
                continue;
            }
            $score = (int) $call->csat_score;
            $followup = $score >= 4 ? 'not_needed' : $this->pick(['open', 'in_progress', 'resolved']);

            SatisfactionSurvey::create([
                'call_id' => $call->id,
                'customer_id' => $call->customer_id,
                'agent_id' => $call->agent_id,
                'agent_name' => $call->agent_name,
                'score' => $score,
                'level' => SatisfactionSurvey::levelFor($score),
                'comment' => $score >= 4
                    ? 'برخورد خوبی داشتند و موضوع من حل شد. متشکرم.'
                    : ($score === 3 ? 'پاسخگویی متوسط بود، انتظارم بیشتر بود.' : 'مدت زیادی منتظر ماندم و مشکلم حل نشد. لطفاً پیگیری کنید.'),
                'followup_status' => $followup,
                'followup_note' => $score >= 4 ? null : 'پیگیری توسط سرپرست مرکز تماس انجام و نتیجه در پرونده ثبت شد.',
                'created_at' => $call->started_at,
            ]);
        }
    }

    private function seedIvr(): void
    {
        $rows = [
            ['1', 'پشتیبانی فنی', 'queue', 'تیم پشتیبانی فنی', 30, 1840, 284],
            ['2', 'امور مالی و تسویه', 'queue', 'تیم مالی', 30, 1320, 312],
            ['3', 'ثبت شکایت', 'create_request', 'صف شکایات', 45, 960, 402],
            ['4', 'درخواست درگاه جدید', 'queue', 'تیم پذیرندگان', 30, 740, 356],
            ['5', 'احراز هویت', 'queue', 'تیم KYC', 30, 610, 268],
            ['0', 'ارتباط با اپراتور', 'queue', 'صف عمومی', 60, 2280, 198],
            ['8', 'نظرسنجی رضایت', 'survey', 'نظرسنجی پایان تماس', 30, 540, 96],
            ['9', 'تکرار منو', 'repeat', 'منو اصلی', 10, 320, 12],
        ];

        foreach ($rows as [$key, $label, $action, $target, $timeout, $hits, $avg]) {
            IvrMenu::create([
                'menu_key' => $key,
                'label' => $label,
                'description' => 'گزینه '.$key.' منوی اصلی تلفن گویا',
                'action' => $action,
                'target' => $target,
                'enabled' => true,
                'timeout_sec' => $timeout,
                'hits' => $hits,
                'avg_handle_sec' => $avg,
                'updated_at' => now()->subDays(mt_rand(1, 20)),
            ]);
        }
    }

    private function seedSla(): void
    {
        foreach ([
            ['SLA-COMPLAINT', 'شکایات', 'complaint', 60, 24, 75],
            ['SLA-SUPPORT', 'پشتیبانی فنی', 'support', 45, 12, 75],
            ['SLA-FINANCE', 'امور مالی و تسویه', 'settlement', 60, 24, 80],
            ['SLA-GATEWAY', 'درگاه پرداخت', 'gateway', 90, 48, 75],
            ['SLA-KYC', 'احراز هویت', 'kyc', 120, 72, 80],
            ['SLA-DEFAULT', 'سایر درخواستها', null, 60, 24, 75],
        ] as [$code, $name, $type, $first, $resolution, $warning]) {
            SlaPolicy::create([
                'code' => $code,
                'name' => $name,
                'request_type' => $type,
                'first_response_minutes' => $first,
                'resolution_hours' => $resolution,
                'warning_ratio' => $warning,
                'active' => true,
            ]);
        }
    }

    private function seedKpis(): void
    {
        $rows = [
            ['میانگین زمان پاسخ اولیه', 'service', 11.4, 'دقیقه', 15, -8.2, 'متوسط زمان بین ثبت درخواست تا اولین پاسخ کارشناس'],
            ['میانگین زمان حل درخواست', 'service', 6.8, 'ساعت', 12, -5.1, 'متوسط زمان از ثبت تا بسته شدن پرونده'],
            ['نرخ رعایت SLA', 'compliance', 92.6, '٪', 95, 2.4, 'درصد درخواستهای حلشده در مهلت تعیینشده'],
            ['امتیاز رضایت مشتری (CSAT)', 'satisfaction', 4.2, 'از ۵', 4.5, 3.1, 'میانگین امتیاز نظرسنجی انتهای تماس'],
            ['درصد تماسهای رهاشده', 'call', 6.8, '٪', 5, -1.2, 'نسبت تماسهایی که قبل از پاسخ اپراتور قطع شدهاند'],
            ['تعداد تماسهای پاسخ دادهشده', 'call', 3214, 'تماس', 3000, 7.8, 'تعداد کل تماسهای ورودی پاسخ دادهشده'],
            ['تعداد شکایات ثبتشده', 'complaint', 148, 'مورد', 120, -12.4, 'تعداد شکایات ثبتشده در بازه زمانی'],
            ['نرخ حل شکایت در بار اول', 'complaint', 78.4, '٪', 85, 4.6, 'درصد شکایات حلشده بدون نیاز به ارجاع مجدد'],
            ['تعداد درخواستهای ارجاعشده', 'service', 32, 'مورد', 20, -6.2, 'درخواستهای ارجاعشده به سطوح بالاتر اجرایی'],
            ['پوشش نظرسنجی تماسها', 'satisfaction', 61.2, '٪', 80, 5.4, 'درصد تماسهایی که نظرسنجی انتهای آنها تکمیل شده است'],
        ];

        foreach ($rows as [$name, $category, $value, $unit, $target, $trend, $description]) {
            KpiSnapshot::create([
                'name' => $name,
                'category' => $category,
                'value' => $value,
                'unit' => $unit,
                'target' => $target,
                'trend' => $trend,
                'period' => '30d',
                'description' => $description,
                'captured_at' => now(),
            ]);
        }
    }

    private function seedAudit(array $users): void
    {
        $actions = ['ورود به پنل', 'ویرایش درخواست', 'تغییر وضعیت شکایت', 'ارسال پاسخ', 'تغییر تنظیمات SLA', 'خروجی گزارش', 'ایجاد کاربر', 'تغییر دسترسی'];
        $entities = ['درخواست', 'شکایت', 'مشتری', 'کاربر', 'تنظیمات', 'گزارش'];

        for ($i = 0; $i < 30; $i++) {
            AuditLog::create([
                'actor_id' => $this->pick($users)->id,
                'actor_name' => $this->pick($users)->name,
                'action' => $this->pick($actions),
                'entity' => $this->pick($entities),
                'target' => $this->pick(['REQ-2481', 'REQ-2492', 'C-10244', 'تنظیمات SLA', 'CMP-0004']),
                'ip' => mt_rand(2, 185).'.'.mt_rand(0, 250).'.'.mt_rand(0, 250).'.'.mt_rand(2, 250),
                'user_agent' => $this->pick(['Chrome 131 / Windows', 'Safari 18 / macOS', 'Firefox / Linux']),
                'status' => mt_rand(0, 100) < 92 ? 'success' : 'failed',
                'created_at' => now()->subDays(mt_rand(0, 20))->setTime(mt_rand(7, 23), mt_rand(0, 59)),
            ]);
        }
    }

    private function seedRetention(): void
    {
        foreach ([
            ['سوابق درخواستها و خدمات', '۱-۵-۱-۴', 24, 12480],
            ['گزارشهای پاسخگویی و تحلیل', '۱-۵-۱-۶', 12, 8420],
            ['روند رسیدگی به شکایات', '۱-۵-۱-۸', 12, 3180],
            ['شاخصهای عملیاتی و آماری', '۵-۳-۳', 12, 6480],
            ['نتایج نظرسنجی و اقدامات اصلاحی', '۶-۷', 12, 2960],
            ['گزارشهای ارزیابی مرکز تماس', '۷-۴', 24, 1420],
        ] as [$entity, $clause, $months, $count]) {
            RetentionPolicy::create([
                'entity' => $entity,
                'clause' => $clause,
                'retention_months' => $months,
                'record_count' => $count,
                'status' => 'active',
            ]);
        }
    }

    private function seedSettings(): void
    {
        foreach ([
            ['sla_first_response', 'مهلت پاسخ اولیه (دقیقه)', '60', 'sla'],
            ['sla_resolution', 'مهلت حل نهایی (ساعت)', '24', 'sla'],
            ['sla_warning_ratio', 'آستانه هشدار SLA (٪)', '75', 'sla'],
            ['ivr_timeout', 'زمان انتظار منو (ثانیه)', '30', 'ivr'],
            ['survey_enabled', 'نظرسنجی انتهای تماس', '1', 'survey'],
            ['escalation_email', 'ایمیل ارجاع اضطراری', 'escalation@finopal.ir', 'escalation'],
            // اتصال به مرکز تماس نواتل — حالت آزمایشی تا واردکردن توکن واقعی
            ['novatel_enabled', 'اتصال نواتل فعال', '1', 'novatel'],
            ['novatel_sandbox', 'حالت آزمایشی نواتل', '1', 'novatel'],
            ['novatel_tenant', 'نام مستأجر نواتل', '', 'novatel'],
            ['novatel_admin_phone', 'شمارهٔ ادمین مرکز تلفن', '', 'novatel'],
        ] as [$key, $label, $value, $category]) {
            AppSetting::create(compact('key', 'label', 'value', 'category'));
        }
    }

    private function seedNotifications(): void
    {
        foreach ([
            ['چند درخواست دارای نقض SLA', 'تعدادی از درخواستها خارج از مهلت تعیینشده باقی ماندهاند.', 'dan', 'مدیران', '/crm/requests'],
            ['تغییر سقف درخواست شد', 'یک پذیرنده درخواست افزایش سقف روزانه ثبت نمود.', 'info', 'مدیریت', '/crm/requests'],
            ['نظرسنجی جدید با امتیاز کم', 'یک مشتری امتیاز ۲ به کارشناس مرکز تماس داده است.', 'warn', 'سرپرست', '/crm/surveys'],
            ['گزارش روزانه آماده شد', 'گزارش عملکرد مرکز تماس برای امروز تولید گردید.', 'ok', 'همه', '/crm/reports'],
        ] as [$title, $body, $type, $audience, $link]) {
            Notification::create([
                'title' => $title,
                'body' => $body,
                'type' => $type,
                'audience' => $audience,
                'is_read' => mt_rand(0, 100) < 40,
                'link' => $link,
                'created_at' => now()->subMinutes(mt_rand(5, 600)),
            ]);
        }
    }
}
