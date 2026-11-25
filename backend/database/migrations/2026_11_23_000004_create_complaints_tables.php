<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('complaints', function (Blueprint $table) {
            $table->id();
            $table->string('code', 30)->unique();
            $table->foreignId('request_id')->constrained()->cascadeOnDelete();
            $table->foreignId('customer_id')->constrained()->cascadeOnDelete();
            $table->string('subject');
            $table->text('description')->nullable();
            $table->string('severity', 20)->default('medium');
            $table->string('status', 30)->default('registered');
            $table->string('root_cause')->nullable();
            $table->string('action_taken')->nullable();
            $table->text('resolution_note')->nullable();
            $table->boolean('satisfied')->default(false);
            $table->foreignId('owner_id')->nullable()->constrained('users')->nullOnDelete();
            $table->timestamp('sla_due_at')->nullable();
            $table->string('sla_state', 20)->default('on_time');
            $table->timestamps();
            $table->index(['status', 'severity']);
        });

        Schema::create('complaint_followups', function (Blueprint $table) {
            $table->id();
            $table->foreignId('complaint_id')->constrained()->cascadeOnDelete();
            $table->string('actor_name');
            $table->string('action', 60);
            $table->text('note')->nullable();
            $table->timestamp('created_at')->nullable();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('complaint_followups');
        Schema::dropIfExists('complaints');
    }
};
