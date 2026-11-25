<?php
// ابزار بررسی: همهٔ مقادیر ستون‌های شمارشی و زمان‌ها را برای یافتن ناسازگاری برچسب و تاریخ میلادی فهرست می‌کند.
require __DIR__ . '/../backend/vendor/autoload.php';
$app = require __DIR__ . '/../backend/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use Illuminate\Support\Facades\DB;

$tables = array_map(fn($t) => $t->name, DB::select("select name from sqlite_master where type='table' and name not like 'sqlite_%'"));
foreach ($tables as $t) {
    echo "== $t\n";
    $cols = DB::select("PRAGMA table_info('$t')");
    foreach ($cols as $c) {
        $type = strtolower($c->type);
        if (!str_contains($type, 'char') && !str_contains($type, 'text') && !str_contains($type, 'date') && !str_contains($type, 'time')) continue;
        $vals = DB::table($t)->select($c->name)->whereNotNull($c->name)->distinct()->limit(40)->pluck($c->name)->all();
        $short = array_map(fn($v) => is_string($v) ? mb_substr($v, 0, 40) : (string) $v, $vals);
        echo "   {$c->name}: " . implode(' | ', $short) . "\n";
    }
}
