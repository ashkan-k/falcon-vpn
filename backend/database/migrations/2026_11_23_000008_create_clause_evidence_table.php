<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * مدارک و شواهد انطباق هر بند از سند الزامات شاپرک.
 * برای بندهایی که شاهد آن‌ها سند بیرونی است (NDA/SLA امضاشده، گزارش تست نفوذ،
 * گزارش تداوم خدمت) نسخهٔ اسکن‌شده در سامانه نگهداری می‌شود.
 */
return new class extends Migration
{
    public function up(): void
    {
        Schema::create('clause_evidence', function (Blueprint $table) {
            $table->id();
            $table->string('clause', 20)->index();
            $table->string('title', 180);
            $table->string('original_name');
            $table->string('path');
            $table->string('mime', 120)->nullable();
            $table->unsignedBigInteger('size')->default(0);
            $table->date('effective_date')->nullable();
            $table->date('expires_at')->nullable();
            $table->unsignedBigInteger('uploaded_by')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('clause_evidence');
    }
};
