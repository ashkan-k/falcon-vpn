<?php
// پاک‌سازی داده‌های آزمایشی که در تست‌های خودکار ساخته شده‌اند
require __DIR__.'/../backend/vendor/autoload.php';
$app = require_once __DIR__.'/../backend/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\AmlAssessment;
use App\Models\Call;
use App\Models\Complaint;
use App\Models\ComplaintFollowup;
use App\Models\CrmRequest;
use App\Models\Customer;
use App\Models\ImprovementAction;
use App\Models\KnowledgeArticle;
use App\Models\RequestHistory;
use App\Models\RequestMessage;
use App\Models\SatisfactionSurvey;
use App\Models\User;

$report = [];

// ۱) کاربران تستی
$users = User::where('email', 'like', 'qa.%@finopal.ir')->orWhere('email', 'like', 'crud.user%')->get();
foreach ($users as $u) {
    $audit = DB::table('audit_logs')->where('actor_id', $u->id)->count();
    if ($audit === 0) {
        $u->delete();
        $report[] = "user #{$u->id} {$u->email}";
    }
}

// ۲) شکایات تستی
$complaints = Complaint::where('subject', 'like', '%تست%')->get();
foreach ($complaints as $c) {
    ComplaintFollowup::where('complaint_id', $c->id)->delete();
    $report[] = "complaint #{$c->id} {$c->subject}";
    $c->delete();
}

// ۳) درخواست‌های تستی
$reqs = CrmRequest::where(function ($q) {
    $q->where('subject', 'like', '%تست خودکار%')
        ->orWhere('subject', 'like', 'درخواست تست%')
        ->orWhere('subject', 'like', 'شکایت تست%')
        ->orWhere('subject', 'like', '%دیباگ%');
})->get();
foreach ($reqs as $r) {
    RequestHistory::where('request_id', $r->id)->delete();
    RequestMessage::where('request_id', $r->id)->delete();
    SatisfactionSurvey::where('request_id', $r->id)->delete();
    $report[] = "request #{$r->id} {$r->subject}";
    $r->delete();
}

// ۴) تماس‌های تستی (از شماره‌های ساختگی تست)
$calls = Call::where(function ($q) {
    $q->where('notes', 'تست')->orWhere('notes', 'تست خودکار');
})->get();
foreach ($calls as $c) {
    $report[] = "call #{$c->id} {$c->phone}";
    $c->delete();
}

// ۵) مقالات تستی پایگاه دانش
$arts = KnowledgeArticle::where('title', 'like', '%تست%')->orWhere('title', 'like', 'دیباگ%')->orWhere('title', 'like', '%217084%')->get();
foreach ($arts as $a) {
    $report[] = "kb #{$a->id} {$a->title}";
    $a->delete();
}

// ۶) مشتریان تستی
$custs = Customer::where('name', 'like', 'مشتری تست%')->get();
foreach ($custs as $c) {
    $report[] = "customer #{$c->id} {$c->name}";
    $c->delete();
}

echo "حذف‌شده‌ها:\n".implode("\n", $report)."\n";
echo 'تعداد: '.count($report)."\n";
echo 'باقی‌مانده: مشتری='.Customer::count().' درخواست='.CrmRequest::count().' شکایت='.Complaint::count().' تماس='.Call::count().' کاربر='.User::count().' مقاله='.KnowledgeArticle::count()."\n";
