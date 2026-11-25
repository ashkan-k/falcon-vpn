<?php

namespace App\Support;

/**
 * برچسب‌های فارسی مقادیر شمارشی (enum) برای ذخیره در تاریخچه، لاگ ممیزی و خروجی‌ها.
 * هیچ مقدار انگلیسی نباید مستقیم در متن قابل نمایش به کاربر قرار بگیرد.
 */
class Fa
{
    public const REQUEST_STATUS = [
        'new' => 'جدید',
        'open' => 'باز',
        'in_progress' => 'در حال بررسی',
        'pending_customer' => 'منتظر مشتری',
        'escalated' => 'ارجاع به سطح بالاتر',
        'resolved' => 'حل‌شده',
        'closed' => 'بسته‌شده',
        'reopened' => 'بازگشایی‌شده',
        'cancelled' => 'لغو‌شده',
    ];

    public const COMPLAINT_STATUS = [
        'registered' => 'ثبت‌شده',
        'investigating' => 'در حال بررسی',
        'action_taken' => 'اقدام انجام‌شده',
        'awaiting_customer' => 'منتظر تأیید مشتری',
        'satisfied' => 'رضایت کسب‌شده',
        'unsatisfied' => 'نارضایتی',
        'closed' => 'بسته‌شده',
    ];

    public const CALL_STATUS = [
        'answered' => 'پاسخ داده‌شده',
        'abandoned' => 'رهاشده',
        'missed' => 'بی‌پاسخ',
        'busy' => 'مشغول',
        'voicemail' => 'پیام صوتی',
        'callback' => 'درخواست تماس مجدد',
    ];

    public const REQUEST_TYPE = [
        'complaint' => 'شکایت',
        'inquiry' => 'پرسش',
        'support' => 'پشتیبانی فنی',
        'settlement' => 'تسویه و مالی',
        'gateway' => 'درگاه پرداخت',
        'kyc' => 'احراز هویت',
        'limit' => 'سقف تراکنش',
        'refund' => 'بازپرداخت',
        'other' => 'سایر',
    ];

    public const PRIORITY = [
        'low' => 'کم',
        'normal' => 'عادی',
        'high' => 'بالا',
        'urgent' => 'اضطراری',
    ];

    public const CHANNEL = [
        'phone' => 'تلفن',
        'ivr' => 'تلفن گویا',
        'email' => 'ایمیل',
        'sms' => 'پیامک',
        'chat' => 'چت آنلاین',
        'portal' => 'پنل مشتری',
        'social' => 'شبکه اجتماعی',
        'in_person' => 'حضوری',
    ];

    public const DIRECTION = [
        'inbound' => 'ورودی',
        'outbound' => 'خروجی',
    ];

    public const SEVERITY = [
        'low' => 'کم',
        'medium' => 'متوسط',
        'high' => 'بالا',
        'critical' => 'بحرانی',
    ];

    public const FOLLOWUP_STATUS = [
        'pending' => 'در انتظار',
        'in_progress' => 'در حال پیگیری',
        'done' => 'انجام‌شده',
        'no_answer' => 'پاسخ نداد',
    ];

    public const IMPROVEMENT_STATUS = [
        'open' => 'باز',
        'in_progress' => 'در حال اجرا',
        'done' => 'انجام‌شده',
    ];

    public const KNOWLEDGE_STATUS = [
        'draft' => 'پیش‌نویس',
        'published' => 'منتشرشده',
        'archived' => 'بایگانی‌شده',
    ];

    public const AML_ANSWER = [
        'yes' => 'بله',
        'partial' => 'تا حدی',
        'no' => 'خیر',
    ];

    public const SLA_STATE = [
        'on_time' => 'در محدوده',
        'at_risk' => 'نزدیک انقضا',
        'breached' => 'نقض‌شده',
    ];

    public const ROLE = [
        'super_admin' => 'مدیر ارشد',
        'crm_manager' => 'مدیر ارتباط با مشتریان',
        'supervisor' => 'سرپرست مرکز تماس',
        'agent' => 'کارشناس مرکز تماس',
        'qa' => 'کارشناس تضمین کیفیت',
        'auditor' => 'حسابرس',
    ];

    public const CUSTOMER_TYPE = [
        'merchant' => 'پذیرنده',
        'individual' => 'شخص حقیقی',
        'legal' => 'شخص حقوقی',
        'agent' => 'نماینده',
    ];

    public const CUSTOMER_STATUS = [
        'active' => 'فعال',
        'inactive' => 'غیرفعال',
        'blocked' => 'مسدود',
        'prospect' => 'سرنخ',
    ];

    public const SURVEY_LEVEL = [
        'very_satisfied' => 'خیلی راضی',
        'satisfied' => 'راضی',
        'neutral' => 'بی‌نظر',
        'dissatisfied' => 'ناراضی',
        'very_dissatisfied' => 'خیلی ناراضی',
    ];

    public const SURVEY_FOLLOWUP = [
        'pending' => 'در انتظار پیگیری',
        'in_progress' => 'در حال پیگیری',
        'resolved' => 'پیگیری و حل شد',
        'done' => 'پیگیری شد',
        'not_needed' => 'نیازی به پیگیری نیست',
    ];

    public const IVR_ACTION = [
        'queue' => 'انتقال به صف کارشناسان',
        'play' => 'پخش پیام صوتی',
        'voicemail' => 'صندوق پیام صوتی',
        'survey' => 'نظرسنجی رضایت',
        'complaint' => 'ثبت شکایت',
        'repeat' => 'تکرار منو',
        'operator' => 'اتصال به اپراتور',
    ];

    public const CONTRACT_STATUS = [
        'active' => 'جاری',
        'onboarding' => 'در حال راه‌اندازی',
        'expired' => 'منقضی',
        'suspended' => 'معلق',
    ];

    /** برچسب یک مقدار از هر نقشه؛ مقدار لاتین ناشناخته «—» می‌شود تا هیچ‌گاه خام نمایش داده نشود */
    public static function of(array $map, ?string $value): string
    {
        if ($value === null || $value === '') {
            return '—';
        }
        if (isset($map[$value])) {
            return $map[$value];
        }

        return preg_match('/[\x{0600}-\x{06FF}]/u', $value) ? $value : '—';
    }

    public static function requestStatus(?string $v): string
    {
        return self::of(self::REQUEST_STATUS, $v);
    }

    public static function complaintStatus(?string $v): string
    {
        return self::of(self::COMPLAINT_STATUS, $v);
    }

    public static function callStatus(?string $v): string
    {
        return self::of(self::CALL_STATUS, $v);
    }
}
