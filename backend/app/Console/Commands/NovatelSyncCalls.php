<?php

namespace App\Console\Commands;

use App\Models\AppSetting;
use App\Services\Novatel\CallSync;
use App\Services\Novatel\NovatelClient;
use App\Services\Novatel\NovatelException;
use Illuminate\Console\Command;

/**
 * همگام‌سازی گزارش تماس‌ها از نواتل.
 *   php artisan novatel:sync-calls --days=2
 */
class NovatelSyncCalls extends Command
{
    protected $signature = 'novatel:sync-calls {--days=1 : تعداد روزهای گذشته}';

    protected $description = 'دریافت گزارش تماس‌ها از نواتل و ثبت در سامانه';

    public function handle(NovatelClient $client, CallSync $sync): int
    {
        if (! $client->isEnabled()) {
            $this->warn('اتصال نواتل فعال نیست. در صفحهٔ «اتصال به نواتل» آن را فعال کنید.');

            return self::SUCCESS;
        }

        $days = (int) $this->option('days');

        try {
            $result = $sync->syncFromCdr($client, $days);
        } catch (NovatelException $e) {
            $this->error($e->getMessage());

            return self::FAILURE;
        }

        AppSetting::query()->updateOrCreate(
            ['key' => 'novatel_last_sync'],
            ['label' => 'آخرین همگام‌سازی نواتل', 'value' => now()->toDateTimeString(), 'category' => 'novatel']
        );

        $this->info(sprintf(
            'همگام‌سازی انجام شد — جدید: %d، بروزرسانی: %d، رد‌شده: %d (%s)',
            $result['created'],
            $result['updated'],
            $result['skipped'],
            $client->isSandbox() ? 'حالت آزمایشی' : 'اتصال واقعی'
        ));

        return self::SUCCESS;
    }
}
