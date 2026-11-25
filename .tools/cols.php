<?php
require __DIR__ . '/../backend/vendor/autoload.php';
$app = require __DIR__ . '/../backend/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

foreach (['calls','complaints','customers','satisfaction_surveys','audit_logs','outsourcing_contracts','aml_assessments','improvement_actions','knowledge_articles','requests','users'] as $t) {
    echo $t . ': ' . implode(',', Illuminate\Support\Facades\Schema::getColumnListing($t)) . PHP_EOL;
}
