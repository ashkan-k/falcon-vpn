<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class WorkShift extends Model
{
    protected $guarded = [];

    protected function casts(): array
    {
        return [
            'days' => 'array',
        ];
    }
}
