<?php

namespace App\Support;

use Carbon\CarbonInterface;

/**
 * تبدیل تاریخ میلادی به شمسی برای خروجی‌ها (CSV، PDF، لاگ) با ارقام فارسی.
 * الگوریتم استاندارد تبدیل تقویم جلالی.
 */
class Jalali
{
    /** رقم‌های لاتین را به فارسی تبدیل می‌کند */
    public static function faDigits(string $value): string
    {
        return strtr($value, [
            '0' => '۰', '1' => '۱', '2' => '۲', '3' => '۳', '4' => '۴',
            '5' => '۵', '6' => '۶', '7' => '۷', '8' => '۸', '9' => '۹',
        ]);
    }

    /** @return array{0:int,1:int,2:int} [سال، ماه، روز] شمسی */
    public static function toJalali(int $gy, int $gm, int $gd): array
    {
        // تعداد روزهای گذشته از ابتدای سال میلادی تا اول ماه (فروردین = ۰)
        $gDaysBefore = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];

        $gy2 = ($gm > 2) ? ($gy + 1) : $gy;
        $days = 355666 + (365 * $gy) + intdiv($gy2 + 3, 4) - intdiv($gy2 + 99, 100)
            + intdiv($gy2 + 399, 400) + $gd + $gDaysBefore[$gm - 1];

        $jy = -1595 + (33 * intdiv($days, 12053));
        $days %= 12053;
        $jy += 4 * intdiv($days, 1461);
        $days %= 1461;
        if ($days > 365) {
            $jy += intdiv($days - 1, 365);
            $days = ($days - 1) % 365;
        }

        if ($days < 186) {
            $jm = 1 + intdiv($days, 31);
            $jd = 1 + ($days % 31);
        } else {
            $jm = 7 + intdiv($days - 186, 30);
            $jd = 1 + (($days - 186) % 30);
        }

        return [$jy, $jm, $jd];
    }

    /** تاریخ شمسی به شکل ۱۴۰۵/۰۹/۰۲ */
    public static function date(?CarbonInterface $at, bool $faDigits = true): string
    {
        if (! $at) {
            return '—';
        }
        [$jy, $jm, $jd] = self::toJalali((int) $at->year, (int) $at->month, (int) $at->day);
        $out = sprintf('%04d/%02d/%02d', $jy, $jm, $jd);

        return $faDigits ? self::faDigits($out) : $out;
    }

    /** تاریخ و ساعت شمسی به شکل ۱۴۰۵/۰۹/۰۲ ۱۵:۳۵ */
    public static function dateTime(?CarbonInterface $at, bool $faDigits = true): string
    {
        if (! $at) {
            return '—';
        }
        $out = self::date($at, false).' '.$at->format('H:i');

        return $faDigits ? self::faDigits($out) : $out;
    }
}
