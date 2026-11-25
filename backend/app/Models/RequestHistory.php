<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class RequestHistory extends Model
{
    public $timestamps = false;

    protected $table = 'request_histories';

    protected $guarded = [];

    protected function casts(): array
    {
        return ['created_at' => 'datetime'];
    }

    public function request()
    {
        return $this->belongsTo(CrmRequest::class, 'request_id');
    }
}
