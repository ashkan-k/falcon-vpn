<?php

namespace App\Services\Audit;

use App\Models\AuditLog;
use Illuminate\Http\Request;

class AuditLogger
{
    /**
     * ثبت هر تغییرات حساس — بند ۶-۴ و ۷-۴ الزامات شاپرک
     */
    public function log(
        string $action,
        ?string $entity = null,
        ?string $target = null,
        ?Request $request = null,
        array $meta = [],
        string $status = 'success',
    ): AuditLog {
        $request ??= request();
        $user = $request?->user();

        return AuditLog::create([
            'actor_id' => $user?->id,
            'actor_name' => $user?->name ?: 'سیستم',
            'action' => $action,
            'entity' => $entity,
            'target' => $target,
            'ip' => $request?->ip(),
            'user_agent' => $request?->userAgent(),
            'status' => $status,
            'meta' => $meta ?: null,
            'created_at' => now(),
        ]);
    }
}
