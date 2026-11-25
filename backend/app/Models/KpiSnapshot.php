<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class KpiSnapshot extends Model
{
    protected $table = 'kpi_snapshots';

    protected $guarded = [];

    protected function casts(): array
    {
        return [
            'value' => 'float',
            'target' => 'float',
            'trend' => 'float',
            'captured_at' => 'datetime',
        ];
    }
}
