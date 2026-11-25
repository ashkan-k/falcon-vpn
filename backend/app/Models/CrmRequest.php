<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class CrmRequest extends Model
{
    protected $table = 'requests';

    protected $guarded = [];

    protected $appends = ['customer_name', 'customer_code', 'assignee_name', 'messages_count'];

    protected function casts(): array
    {
        return [
            'tags' => 'array',
            'escalated' => 'boolean',
            'first_response_at' => 'datetime',
            'resolved_at' => 'datetime',
            'sla_due_at' => 'datetime',
        ];
    }

    public function customer()
    {
        return $this->belongsTo(Customer::class);
    }

    public function assignee()
    {
        return $this->belongsTo(User::class, 'assignee_id');
    }

    public function messages()
    {
        return $this->hasMany(RequestMessage::class, 'request_id');
    }

    public function attachments()
    {
        return $this->hasMany(RequestAttachment::class, 'request_id');
    }

    public function history()
    {
        return $this->hasMany(RequestHistory::class, 'request_id')->orderBy('created_at');
    }

    public function complaint()
    {
        return $this->hasOne(Complaint::class, 'request_id');
    }

    public function call()
    {
        return $this->belongsTo(Call::class, 'source_call_id');
    }

    public function survey()
    {
        return $this->hasOne(SatisfactionSurvey::class, 'request_id');
    }

    public function getCustomerNameAttribute(): string
    {
        return $this->customer?->name ?? '—';
    }

    public function getCustomerCodeAttribute(): string
    {
        return $this->customer?->code ?? '—';
    }

    public function getAssigneeNameAttribute(): string
    {
        return $this->assignee?->name ?? 'تخصیصنیافته';
    }

    public function getMessagesCountAttribute(): int
    {
        return (int) $this->messages()->count();
    }
}
