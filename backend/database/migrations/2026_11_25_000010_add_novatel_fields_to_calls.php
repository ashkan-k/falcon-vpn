<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * شناسه‌های سمت نواتل برای هر تماس — اتصال به مرکز تماس نواتل (CCaaS).
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::table('calls', function (Blueprint $table) {
            $table->string('provider_id')->nullable()->after('call_id');
            $table->string('provider_linked_id')->nullable()->after('provider_id');
            $table->string('provider_state')->nullable()->after('status');
            $table->string('recording_file')->nullable()->after('recording_path');
            $table->string('queue_name')->nullable()->after('recording_file');

            $table->index('provider_id');
        });
    }

    public function down(): void
    {
        Schema::table('calls', function (Blueprint $table) {
            $table->dropIndex(['provider_id']);
            $table->dropColumn(['provider_id', 'provider_linked_id', 'provider_state', 'recording_file', 'queue_name']);
        });
    }
};
