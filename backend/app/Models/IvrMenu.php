<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class IvrMenu extends Model
{
    protected $guarded = [];

    protected function casts(): array
    {
        return ['enabled' => 'boolean'];
    }
}
