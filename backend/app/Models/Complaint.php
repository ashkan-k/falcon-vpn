<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Complaint extends Model
{
    protected $guarded = [];

    protected $appends = ['code', 'request_code', 'customer_name'];

    protected function casts(): array
    {
        return [
            'satisfied' => 'boolean',
            'sla_due_at' => 'datetime',
        ];
    }

    public function request()
    {
        return $this->belongsTo(CrmRequest::class, 'request_id');
    }

    public function customer()
    {
        return $this->belongsTo(Customer::class);
    }

    public function owner()
    {
        return $this->belongsTo(User::class, 'owner_id');
    }

    public function followups()
    {
        return $this->hasMany(ComplaintFollowup::class)->orderBy('created_at');
    }

    public function getCodeAttribute(): string
    {
        return 'CMP-'.str_pad((string) $this->id, 4, '0', STR_PAD_LEFT);
    }

    public function getRequestCodeAttribute(): string
    {
        return $this->request?->code ?? '—';
    }

    public function getCustomerNameAttribute(): string
    {
        return $this->customer?->name ?? '—';
    }
}
