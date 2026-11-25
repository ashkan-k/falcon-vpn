<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('calls', function (Blueprint $table) {
            $table->id();
            $table->string('call_id', 40)->unique();
            $table->foreignId('customer_id')->nullable()->constrained()->nullOnDelete();
            $table->string('phone', 30);
            $table->string('direction', 12)->default('inbound');
            $table->string('ivr_key', 5)->nullable();
            $table->string('ivr_path')->nullable();
            $table->string('status', 20)->default('answered');
            $table->foreignId('agent_id')->nullable()->constrained('users')->nullOnDelete();
            $table->timestamp('started_at');
            $table->timestamp('answered_at')->nullable();
            $table->timestamp('ended_at')->nullable();
            $table->unsignedInteger('duration_sec')->default(0);
            $table->unsignedInteger('wait_sec')->default(0);
            $table->string('recording_path')->nullable();
            $table->foreignId('request_id')->nullable()->constrained()->nullOnDelete();
            $table->unsignedTinyInteger('csat_score')->nullable();
            $table->text('notes')->nullable();
            $table->timestamps();
            $table->index('started_at');
            $table->index(['status', 'ivr_key']);
        });

        Schema::create('ivr_menus', function (Blueprint $table) {
            $table->id();
            $table->string('menu_key', 5)->unique();
            $table->string('label');
            $table->text('description')->nullable();
            $table->string('action', 30)->default('queue');
            $table->string('target')->nullable();
            $table->boolean('enabled')->default(true);
            $table->unsignedInteger('timeout_sec')->default(30);
            $table->unsignedInteger('hits')->default(0);
            $table->unsignedInteger('avg_handle_sec')->default(0);
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('ivr_menus');
        Schema::dropIfExists('calls');
    }
};
