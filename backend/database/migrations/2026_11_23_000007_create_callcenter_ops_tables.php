<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        // بند ۵-۱-۲ — نگهداری یک‌سالهٔ ضبط مکالمات
        Schema::table('calls', function (Blueprint $table) {
            $table->timestamp('recording_until')->nullable()->after('recording_path');
        });

        // بند ۵-۱-۳ — مستند کانال‌های ارتباطی و فلوچارت ارائهٔ خدمات
        Schema::create('service_channels', function (Blueprint $table) {
            $table->id();
            $table->string('code', 20)->unique();
            $table->string('name');
            $table->string('type', 20);
            $table->text('description')->nullable();
            $table->string('availability', 60)->nullable();
            $table->string('contact', 80)->nullable();
            $table->string('owner', 80)->nullable();
            $table->unsignedTinyInteger('sla_minutes')->default(60);
            $table->unsignedInteger('sort_order')->default(0);
            $table->boolean('active')->default(true);
            $table->timestamps();
        });

        // بند ۵-۱-۷ و ۵-۳-۲ — پایگاه دانش مرکز تماس
        Schema::create('knowledge_articles', function (Blueprint $table) {
            $table->id();
            $table->string('code', 20)->unique();
            $table->string('category', 40);
            $table->string('title');
            $table->text('problem');
            $table->text('resolution');
            $table->string('escalation_level', 40)->default('کارشناس ارشد');
            $table->string('keywords')->nullable();
            $table->string('owner', 80)->nullable();
            $table->string('status', 20)->default('published');
            $table->unsignedInteger('usage_count')->default(0);
            $table->timestamp('reviewed_at')->nullable();
            $table->timestamps();
            $table->index('category');
        });

        // بند ۵-۲-۱ — شیفت‌بندی ۷*۲۴
        Schema::create('work_shifts', function (Blueprint $table) {
            $table->id();
            $table->string('code', 20)->unique();
            $table->string('title');
            $table->string('start_time', 5);
            $table->string('end_time', 5);
            $table->json('days');
            $table->unsignedTinyInteger('agents_count')->default(1);
            $table->unsignedTinyInteger('backup_count')->default(1);
            $table->date('effective_from');
            $table->boolean('published')->default(true);
            $table->string('supervisor')->nullable();
            $table->timestamps();
        });

        // بند ۵-۲-۲ و ۵-۲-۳ — شرح وظایف و سطح دسترسی
        Schema::create('job_descriptions', function (Blueprint $table) {
            $table->id();
            $table->string('code', 20)->unique();
            $table->string('title');
            $table->string('role', 40);
            $table->text('responsibilities');
            $table->string('access_level', 40);
            $table->json('modules');
            $table->date('updated_on');
            $table->string('status', 20)->default('active');
            $table->timestamps();
        });

        // بند ۵-۲-۴ و ۵-۲-۵ — دوره‌های آموزشی و اثربخشی
        Schema::create('training_courses', function (Blueprint $table) {
            $table->id();
            $table->string('code', 20)->unique();
            $table->string('title');
            $table->string('audience', 60);
            $table->json('topics');
            $table->date('held_on');
            $table->unsignedTinyInteger('hours')->default(2);
            $table->unsignedTinyInteger('participants')->default(0);
            $table->unsignedTinyInteger('effectiveness')->default(0);
            $table->date('next_due_on')->nullable();
            $table->string('status', 20)->default('done');
            $table->text('notes')->nullable();
            $table->timestamps();
        });

        // بند ۷-۱ تا ۷-۵ — برون‌سپاری و نظارت
        Schema::create('outsourcing_contracts', function (Blueprint $table) {
            $table->id();
            $table->string('code', 20)->unique();
            $table->string('vendor');
            $table->string('scope');
            $table->unsignedTinyInteger('sla_hours')->default(24);
            $table->boolean('nda_signed')->default(false);
            $table->boolean('sla_signed')->default(false);
            $table->date('contract_from');
            $table->date('contract_to');
            $table->date('last_audit_on')->nullable();
            $table->date('next_audit_on')->nullable();
            $table->unsignedTinyInteger('score')->default(0);
            $table->string('status', 20)->default('active');
            $table->text('notes')->nullable();
            $table->timestamps();
        });

        // بند ۵-۱-۹ — خودارزیابی انطباق و امنیت اطلاعات
        Schema::create('aml_assessments', function (Blueprint $table) {
            $table->id();
            $table->string('clause', 20);
            $table->string('item');
            $table->string('answer', 12)->default('yes');
            $table->text('evidence')->nullable();
            $table->string('owner', 80)->nullable();
            $table->date('assessed_on');
            $table->timestamps();
        });

        // بند ۵-۳-۳ و ۶-۵ — اقدامات اصلاحی و تحلیل ماهانه
        Schema::create('improvement_actions', function (Blueprint $table) {
            $table->id();
            $table->string('clause', 20);
            $table->string('title');
            $table->string('source', 80);
            $table->string('owner', 80);
            $table->date('due_on');
            $table->string('status', 20)->default('open');
            $table->text('result')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('improvement_actions');
        Schema::dropIfExists('aml_assessments');
        Schema::dropIfExists('outsourcing_contracts');
        Schema::dropIfExists('training_courses');
        Schema::dropIfExists('job_descriptions');
        Schema::dropIfExists('work_shifts');
        Schema::dropIfExists('knowledge_articles');
        Schema::dropIfExists('service_channels');
        Schema::table('calls', function (Blueprint $table) {
            $table->dropColumn('recording_until');
        });
    }
};
