<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class RequestAttachment extends Model
{
    protected $table = 'request_attachments';

    protected $guarded = [];

    public function request()
    {
        return $this->belongsTo(CrmRequest::class, 'request_id');
    }
}
