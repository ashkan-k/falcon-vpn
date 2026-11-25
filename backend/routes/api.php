<?php

use App\Http\Controllers\Api\Crm\AdminController;
use App\Http\Controllers\Api\Crm\AuthController;
use App\Http\Controllers\Api\Crm\CallController;
use App\Http\Controllers\Api\Crm\ComplaintController;
use App\Http\Controllers\Api\Crm\CustomerController;
use App\Http\Controllers\Api\Crm\DashboardController;
use App\Http\Controllers\Api\Crm\ExportController;
use App\Http\Controllers\Api\Crm\GovernanceController;
use App\Http\Controllers\Api\Crm\IntegrationController;
use App\Http\Controllers\Api\Crm\IvrController;
use App\Http\Controllers\Api\Crm\KpiController;
use App\Http\Controllers\Api\Crm\ReportController;
use App\Http\Controllers\Api\Crm\RequestController;
use App\Http\Controllers\Api\Crm\SurveyController;
use Illuminate\Support\Facades\Route;

// شناسههای عددی هستند؛ مقدار نامعتبری مانند "undefined" نباید به کنترلر برسد.
Route::pattern('id', '[0-9]+');

Route::prefix('v1')->group(function () {
    Route::post('/auth/login', [AuthController::class, 'login'])->middleware('throttle:10,1');

    // وب‌هوک نواتل — با هدر ApiKey اعتبارسنجی می‌شود، نه توکن کاربر
    Route::post('/webhooks/novatel/voip/{event}', [\App\Http\Controllers\Api\Crm\NovatelWebhookController::class, 'voip']);

    Route::middleware('auth:sanctum')->group(function () {
        Route::get('/auth/me', [AuthController::class, 'me']);
        Route::post('/auth/logout', [AuthController::class, 'logout']);

        Route::middleware('crm.perm:dashboard')->group(function () {
            Route::get('/dashboard', [DashboardController::class, 'show']);
        });

        Route::middleware('crm.perm:requests')->group(function () {
            Route::get('/requests', [RequestController::class, 'index']);
            Route::post('/requests', [RequestController::class, 'store']);
            Route::get('/requests/{id}', [RequestController::class, 'show']);
            Route::get('/requests/{id}/history', [RequestController::class, 'history']);
            Route::post('/requests/{id}/status', [RequestController::class, 'updateStatus']);
            Route::post('/requests/{id}/assign', [RequestController::class, 'assign']);
            Route::post('/requests/{id}/reply', [RequestController::class, 'reply']);
        });

        Route::middleware('crm.perm:complaints')->group(function () {
            Route::get('/complaints', [ComplaintController::class, 'index']);
        Route::post('/complaints', [ComplaintController::class, 'store']);
            Route::get('/complaints/{id}', [ComplaintController::class, 'show']);
            Route::post('/complaints/{id}/status', [ComplaintController::class, 'updateStatus']);
            Route::post('/complaints/{id}/followup', [ComplaintController::class, 'followup']);
        });

        Route::middleware('crm.perm:customers')->group(function () {
            Route::get('/customers', [CustomerController::class, 'index']);
            Route::post('/customers', [CustomerController::class, 'store']);
            Route::get('/customers/{id}', [CustomerController::class, 'show']);
            Route::put('/customers/{id}', [CustomerController::class, 'update']);
        });

        Route::middleware('crm.perm:calls')->group(function () {
            Route::get('/calls', [CallController::class, 'index']);
            Route::post('/calls', [CallController::class, 'store']);
            Route::get('/calls/{id}', [CallController::class, 'show']);
        });

        Route::middleware('crm.perm:surveys')->group(function () {
            Route::get('/surveys', [SurveyController::class, 'index']);
            Route::post('/surveys', [SurveyController::class, 'store']);
            Route::post('/surveys/{id}/followup', [SurveyController::class, 'followup']);
        });

        Route::middleware('crm.perm:ivr')->group(function () {
            Route::get('/ivr', [IvrController::class, 'index']);
            Route::put('/ivr/{id}', [IvrController::class, 'update']);
            Route::post('/ivr/{id}/complaint', [IvrController::class, 'registerComplaint']);
        });

        Route::middleware('crm.perm:reports')->group(function () {
            Route::get('/reports/series', [ReportController::class, 'series']);
            Route::get('/reports/summary', [ReportController::class, 'summary']);
            Route::get('/reports/export', [ReportController::class, 'export']);
        });

        // خروجی یکپارچه: csv / xlsx / pdf برای همهٔ فهرست‌ها
        Route::get('/export/{dataset}', [ExportController::class, 'download']);

        Route::middleware('crm.perm:kpi')->group(function () {
            Route::get('/kpi', [KpiController::class, 'index']);
        });

        Route::middleware('crm.perm:users')->group(function () {
            Route::get('/users', [AdminController::class, 'users']);
            Route::post('/users', [AdminController::class, 'storeUser']);
            Route::put('/users/{id}', [AdminController::class, 'updateUser']);
        });

        Route::middleware('crm.perm:audit')->group(function () {
            Route::get('/audit-logs', [AdminController::class, 'auditLogs']);
        });

        Route::middleware('crm.perm:settings')->group(function () {
            Route::get('/settings', [AdminController::class, 'settings']);
            Route::put('/settings/{key}', [AdminController::class, 'updateSetting']);
        });

        Route::middleware('crm.perm:compliance')->group(function () {
            Route::get('/retention', [AdminController::class, 'retention']);
            Route::get('/compliance', [AdminController::class, 'compliance']);
        });

        // بندهای ۵-۱-۳، ۵-۱-۷، ۵-۱-۹، ۵-۲-۱ تا ۵-۲-۵، ۵-۳-۲، ۵-۳-۳، ۶-۵ و ۷-۱ تا ۷-۵
        Route::middleware('crm.perm:knowledge')->group(function () {
            Route::get('/governance/channels', [GovernanceController::class, 'channels']);
            Route::get('/governance/knowledge', [GovernanceController::class, 'knowledge']);
            Route::post('/governance/knowledge', [GovernanceController::class, 'storeKnowledge']);
            Route::put('/governance/knowledge/{id}', [GovernanceController::class, 'updateKnowledge']);
            Route::delete('/governance/knowledge/{id}', [GovernanceController::class, 'deleteKnowledge']);
            Route::post('/governance/knowledge/{id}/use', [GovernanceController::class, 'useKnowledge']);
        });
        Route::middleware('crm.perm:workforce')->group(function () {
            Route::get('/governance/workforce', [GovernanceController::class, 'workforce']);
        });
        Route::middleware('crm.perm:outsourcing')->group(function () {
            Route::get('/governance/outsourcing', [GovernanceController::class, 'outsourcing']);
        });
        Route::middleware('crm.perm:compliance')->group(function () {
            Route::get('/governance/aml', [GovernanceController::class, 'aml']);
            Route::put('/governance/aml/{id}', [GovernanceController::class, 'updateAml']);
            Route::get('/governance/improvements', [GovernanceController::class, 'improvements']);
            Route::put('/governance/improvements/{id}', [GovernanceController::class, 'updateImprovement']);
            Route::get('/compliance/evidence', [GovernanceController::class, 'evidence']);
            Route::post('/compliance/evidence', [GovernanceController::class, 'storeEvidence']);
            Route::get('/compliance/evidence/{id}/download', [GovernanceController::class, 'downloadEvidence']);
            Route::delete('/compliance/evidence/{id}', [GovernanceController::class, 'deleteEvidence']);
        });
        Route::get('/notifications', [AdminController::class, 'notifications']);
        Route::post('/notifications/read-all', [AdminController::class, 'markAllNotificationsRead']);

        /* ================= اتصال به نواتل (CCaaS) ================= */
        Route::middleware('crm.perm:integrations')->group(function () {
            Route::get('/integrations/novatel', [IntegrationController::class, 'show']);
            Route::put('/integrations/novatel', [IntegrationController::class, 'update']);
            Route::post('/integrations/novatel/test', [IntegrationController::class, 'test']);
            Route::post('/integrations/novatel/sync', [IntegrationController::class, 'sync']);
            Route::post('/integrations/novatel/customers/{id}', [IntegrationController::class, 'pushCustomer']);
        });

        // تماس کلیکی و شنیدن ضبط مکالمه برای کارشناسان مرکز تماس
        Route::middleware('crm.perm:calls')->group(function () {
            Route::post('/integrations/novatel/dial', [IntegrationController::class, 'dial']);
            Route::get('/calls/{id}/recording', [IntegrationController::class, 'recording']);
        });

        Route::fallback(function () {
            return response()->json([
                'success' => false,
                'data' => null,
                'meta' => ['request_id' => (string) str()->uuid()],
                'error' => ['code' => 'NOT_FOUND', 'message' => 'منبع درخواستشده یافت نشد.'],
            ], 404);
        });
    });
});
