<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * ماتریس دسترسی کاربر — بند ۵-۲-۳ الزامات شاپرک.
 * اگر کاربر مجوز اختصاصی داشته باشد، جای مجوز پیش‌فرض نقش را می‌گیرد.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->json('permission_overrides')->nullable()->after('twofa_enabled');
        });
    }

    public function down(): void
    {
        Schema::table('users', function (Blueprint $table) {
            $table->dropColumn('permission_overrides');
        });
    }
};
