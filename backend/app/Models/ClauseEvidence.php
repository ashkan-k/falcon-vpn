<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class ClauseEvidence extends Model
{
    protected $table = 'clause_evidence';

    protected $fillable = [
        'clause', 'title', 'original_name', 'path', 'mime', 'size',
        'effective_date', 'expires_at', 'uploaded_by',
    ];

    protected $casts = [
        'effective_date' => 'date:Y-m-d',
        'expires_at' => 'date:Y-m-d',
        'size' => 'integer',
    ];

    protected $hidden = ['path'];

    protected $appends = ['size_label', 'expired'];

    /** اندازهٔ خوانا برای نمایش در جدول */
    public function getSizeLabelAttribute(): string
    {
        $size = (int) $this->size;
        if ($size >= 1048576) {
            return number_format($size / 1048576, 1) . ' MB';
        }
        if ($size >= 1024) {
            return number_format($size / 1024) . ' KB';
        }

        return $size . ' B';
    }

    /** آیا تاریخ اعتبار سند گذشته است؟ */
    public function getExpiredAttribute(): bool
    {
        return $this->expires_at !== null && $this->expires_at->isPast();
    }
}
