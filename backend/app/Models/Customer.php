<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Customer extends Model
{
    protected $guarded = [];

    protected $appends = ['total_requests', 'open_requests', 'satisfaction'];

    protected function casts(): array
    {
        return [
            'tags' => 'array',
            'last_contact_at' => 'datetime',
            'lifetime_value' => 'integer',
        ];
    }

    public function owner()
    {
        return $this->belongsTo(User::class, 'owner_id');
    }

    public function contacts()
    {
        return $this->hasMany(CustomerContact::class);
    }

    public function requests()
    {
        return $this->hasMany(CrmRequest::class);
    }

    public function complaints()
    {
        return $this->hasMany(Complaint::class);
    }

    public function calls()
    {
        return $this->hasMany(Call::class);
    }

    public function surveys()
    {
        return $this->hasMany(SatisfactionSurvey::class);
    }

    public function getTotalRequestsAttribute(): int
    {
        return (int) $this->requests()->count();
    }

    public function getOpenRequestsAttribute(): int
    {
        return (int) $this->requests()->whereNotIn('status', ['resolved', 'closed', 'cancelled'])->count();
    }

    public function getSatisfactionAttribute(): ?float
    {
        $avg = $this->requests()->whereNotNull('satisfaction_score')->avg('satisfaction_score');

        return $avg === null ? null : round((float) $avg, 1);
    }
}
