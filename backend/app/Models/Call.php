<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Call extends Model
{
    protected $guarded = [];

    protected $appends = ['agent_name', 'customer_name'];

    protected function casts(): array
    {
        return [
            'started_at' => 'datetime',
            'answered_at' => 'datetime',
            'ended_at' => 'datetime',
            'recording_until' => 'datetime',
        ];
    }

    public function customer()
    {
        return $this->belongsTo(Customer::class);
    }

    public function agent()
    {
        return $this->belongsTo(User::class, 'agent_id');
    }

    public function request()
    {
        return $this->belongsTo(CrmRequest::class, 'request_id');
    }

    public function survey()
    {
        return $this->hasOne(SatisfactionSurvey::class, 'call_id');
    }

    public function getAgentNameAttribute(): ?string
    {
        return $this->agent?->name;
    }

    public function getCustomerNameAttribute(): ?string
    {
        return $this->customer?->name ?: $this->phone;
    }
}
