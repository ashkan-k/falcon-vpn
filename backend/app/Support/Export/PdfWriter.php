<?php

namespace App\Support\Export;

use Symfony\Component\Process\Process;

/**
 * تولید PDF فارسی از یک جدول، با موتور چاپ Chrome/Edge (شکل‌دهی کامل حروف فارسی و RTL).
 * اگر مرورگر در دسترس نباشد خطای فارسی برگردانده می‌شود تا کاربر از خروجی اکسل استفاده کند.
 */
class PdfWriter
{
    /** @param array<int, array{label:string}> $columns */
    public function __construct(
        private string $title,
        private string $subtitle,
        private array $columns,
        private array $rows,
        private string $org = 'فینوپال — مرکز تماس و مدیریت ارتباط با مشتریان',
    ) {}

    public function save(string $path): void
    {
        $bin = $this->browserBinary();
        if (! $bin) {
            throw new \RuntimeException('مرورگر برای ساخت PDF پیدا نشد. خروجی اکسل را انتخاب کنید یا مسیر مرورگر را در تنظیمات PDF وارد کنید.');
        }

        $html = tempnam(sys_get_temp_dir(), 'crm-pdf-').'.html';
        file_put_contents($html, $this->html());

        $profile = sys_get_temp_dir().DIRECTORY_SEPARATOR.'crm-pdf-profile-'.substr(md5((string) microtime(true)), 0, 8);
        @mkdir($profile, 0777, true);

        $args = [
            $bin,
            '--headless=new',
            '--disable-gpu',
            '--no-sandbox',
            '--no-first-run',
            '--disable-extensions',
            '--no-pdf-header-footer',
            '--user-data-dir='.$profile,
            '--virtual-time-budget=8000',
            '--print-to-pdf='.$path,
            $this->fileUrl($html),
        ];

        $process = new Process($args, null, null, null, 90);
        $process->run();

        @unlink($html);
        $this->removeDir($profile);

        if (! is_file($path) || filesize($path) < 1024) {
            throw new \RuntimeException('ساخت PDF ناموفق بود. دوباره تلاش کنید یا خروجی اکسل بگیرید.');
        }
    }

    private function browserBinary(): ?string
    {
        $configured = (string) config('export.chrome_bin', '');
        $candidates = array_filter([
            $configured,
            'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
            'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
            'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
            'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
            '/usr/bin/google-chrome',
            '/usr/bin/chromium',
            '/usr/bin/chromium-browser',
            '/usr/bin/microsoft-edge',
        ]);

        foreach ($candidates as $candidate) {
            if (is_file($candidate)) {
                return $candidate;
            }
        }

        // جست‌وجو در PATH
        foreach (['chrome', 'google-chrome', 'chromium', 'msedge'] as $name) {
            $found = shell_exec(PHP_OS_FAMILY === 'Windows' ? 'where '.$name.' 2>NUL' : 'command -v '.escapeshellarg($name));
            if (is_string($found) && trim($found) !== '') {
                return trim(strtok($found, "\r\n"));
            }
        }

        return null;
    }

    private function fileUrl(string $path): string
    {
        $normalized = str_replace('\\', '/', $path);
        $normalized = ltrim($normalized, '/');

        return 'file:///'.$normalized;
    }

    private function html(): string
    {
        $head = '';
        foreach ($this->columns as $col) {
            $head .= '<th>'.$this->esc($col['label']).'</th>';
        }

        $body = '';
        foreach ($this->rows as $row) {
            $body .= '<tr>';
            foreach ($this->columns as $i => $col) {
                $value = (string) ($row[$i] ?? '');
                $cls = preg_match('/^[\x{0600}-\x{06FF}\s\p{P}]+$/u', $value) ? 'fa' : 'num';
                $body .= '<td class="'.$cls.'">'.($value === '' ? '—' : $this->esc($value)).'</td>';
            }
            $body .= '</tr>';
        }

        $count = count($this->rows);

        return '<!doctype html><html dir="rtl" lang="fa"><head><meta charset="utf-8"><title>'.$this->esc($this->title).'</title>
<style>
@page { size: A4 landscape; margin: 10mm 8mm 12mm 8mm; }
* { box-sizing: border-box; }
body { font-family: Tahoma, "Vazirmatn", "IRANSans", sans-serif; color: #1b2b3a; margin: 0; font-size: 10px; }
.top { display: flex; align-items: flex-start; justify-content: space-between; border-bottom: 2px solid #1e5fa8; padding-bottom: 6px; margin-bottom: 10px; }
.title { font-size: 16px; font-weight: 700; margin: 0; color: #123f70; }
.sub { font-size: 10px; color: #5a6b7d; margin-top: 3px; }
.org { font-size: 9.5px; color: #5a6b7d; text-align: left; direction: ltr; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
thead { display: table-header-group; }
th { background: #1e5fa8; color: #fff; font-size: 9.5px; font-weight: 700; padding: 5px 4px; border: 1px solid #1e5fa8; text-align: center; }
td { border: 1px solid #d5dce6; padding: 4px; vertical-align: middle; word-wrap: break-word; }
tbody tr:nth-child(even) td { background: #f6f8fb; }
td.fa { text-align: right; }
td.num { text-align: center; direction: ltr; unicode-bidi: isolate; }
.foot { margin-top: 8px; font-size: 8.5px; color: #7a8794; display: flex; justify-content: space-between; }
</style></head><body>
<div class="top">
  <div>
    <p class="title">'.$this->esc($this->title).'</p>
    <p class="sub">'.$this->esc($this->subtitle).'</p>
  </div>
  <div class="org">'.$this->esc($this->org).'</div>
</div>
<table><thead><tr>'.$head.'</tr></thead><tbody>'.$body.'</tbody></table>
<div class="foot"><span>تعداد ردیف: '.$this->esc($this->faDigits((string) $count)).'</span><span>'.$this->esc($this->faDigits($this->nowJalali())).'</span></div>
</body></html>';
    }

    private function nowJalali(): string
    {
        return \App\Support\Jalali::dateTime(now());
    }

    private function faDigits(string $v): string
    {
        return \App\Support\Jalali::faDigits($v);
    }

    private function esc(string $v): string
    {
        return htmlspecialchars($v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }

    private function removeDir(string $dir): void
    {
        if (! is_dir($dir)) {
            return;
        }
        $items = new \RecursiveIteratorIterator(
            new \RecursiveDirectoryIterator($dir, \FilesystemIterator::SKIP_DOTS),
            \RecursiveIteratorIterator::CHILD_FIRST
        );
        foreach ($items as $item) {
            $item->isDir() ? @rmdir($item->getPathname()) : @unlink($item->getPathname());
        }
        @rmdir($dir);
    }
}
