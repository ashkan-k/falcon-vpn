<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('customers', function (Blueprint $table) {
            $table->id();
            $table->string('code', 30)->unique();
            $table->string('name');
            $table->string('type', 30)->default('merchant');
            $table->string('status', 20)->default('active');
            $table->string('phone', 30)->nullable();
            $table->string('email')->nullable();
            $table->string('national_id', 20)->nullable();
            $table->string('company')->nullable();
            $table->string('city', 60)->nullable();
            $table->text('address')->nullable();
            $table->foreignId('owner_id')->nullable()->constrained('users')->nullOnDelete();
            $table->json('tags')->nullable();
            $table->unsignedBigInteger('lifetime_value')->default(0);
            $table->timestamp('last_contact_at')->nullable();
            $table->timestamps();
            $table->index(['status', 'type']);
            $table->index('name');
        });

        Schema::create('customer_contacts', function (Blueprint $table) {
            $table->id();
            $table->foreignId('customer_id')->constrained()->cascadeOnDelete();
            $table->string('channel', 20);
            $table->string('value');
            $table->boolean('is_primary')->default(false);
            $table->string('note')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('customer_contacts');
        Schema::dropIfExists('customers');
    }
};
