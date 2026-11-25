<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('satisfaction_surveys', function (Blueprint $table) {
            $table->id();
            $table->foreignId('call_id')->nullable()->constrained()->cascadeOnDelete();
            $table->foreignId('request_id')->nullable()->constrained()->cascadeOnDelete();
            $table->foreignId('customer_id')->nullable()->constrained()->cascadeOnDelete();
            $table->foreignId('agent_id')->nullable()->constrained('users')->nullOnDelete();
            $table->string('agent_name')->nullable();
            $table->unsignedTinyInteger('score');
            $table->string('level', 30);
            $table->text('comment')->nullable();
            $table->string('followup_status', 20)->default('not_needed');
            $table->text('followup_note')->nullable();
            $table->timestamps();
            $table->index('score');
        });

        Schema::create('sla_policies', function (Blueprint $table) {
            $table->id();
            $table->string('code', 30)->unique();
            $table->string('name');
            $table->string('request_type', 30)->nullable();
            $table->unsignedInteger('first_response_minutes')->default(60);
            $table->unsignedInteger('resolution_hours')->default(24);
            $table->unsignedInteger('warning_ratio')->default(75);
            $table->boolean('active')->default(true);
            $table->timestamps();
        });

        Schema::create('kpi_snapshots', function (Blueprint $table) {
            $table->id();
            $table->string('name');
            $table->string('category', 30);
            $table->decimal('value', 14, 2);
            $table->string('unit', 30)->nullable();
            $table->decimal('target', 14, 2)->nullable();
            $table->decimal('trend', 8, 2)->nullable();
            $table->string('period', 10)->default('30d');
            $table->text('description')->nullable();
            $table->timestamp('captured_at')->nullable();
            $table->timestamps();
        });

        Schema::create('audit_logs', function (Blueprint $table) {
            $table->id();
            $table->unsignedBigInteger('actor_id')->nullable();
            $table->string('actor_name');
            $table->string('action', 60);
            $table->string('entity', 40)->nullable();
            $table->string('target', 80)->nullable();
            $table->string('ip', 45)->nullable();
            $table->string('user_agent')->nullable();
            $table->string('status', 12)->default('success');
            $table->json('meta')->nullable();
            $table->timestamp('created_at')->nullable();
            $table->index('created_at');
            $table->index('actor_id');
        });

        Schema::create('retention_policies', function (Blueprint $table) {
            $table->id();
            $table->string('entity');
            $table->string('clause', 20);
            $table->unsignedInteger('retention_months');
            $table->unsignedBigInteger('record_count')->default(0);
            $table->string('status', 20)->default('active');
            $table->timestamps();
        });

        Schema::create('app_settings', function (Blueprint $table) {
            $table->id();
            $table->string('key', 60)->unique();
            $table->string('label');
            $table->text('value')->nullable();
            $table->string('category', 30)->default('general');
            $table->timestamps();
        });

        Schema::create('notifications', function (Blueprint $table) {
            $table->id();
            $table->string('title');
            $table->text('body')->nullable();
            $table->string('type', 20)->default('info');
            $table->string('audience', 30)->nullable();
            $table->boolean('is_read')->default(false);
            $table->string('link', 120)->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('notifications');
        Schema::dropIfExists('app_settings');
        Schema::dropIfExists('retention_policies');
        Schema::dropIfExists('audit_logs');
        Schema::dropIfExists('kpi_snapshots');
        Schema::dropIfExists('sla_policies');
        Schema::dropIfExists('satisfaction_surveys');
    }
};
