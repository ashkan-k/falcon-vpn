<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class SatisfactionSurvey extends Model
{
    protected $table = 'satisfaction_surveys';

    protected $guarded = [];

    public function call()
    {
        return $this->belongsTo(Call::class);
    }

    public function request()
    {
        return $this->belongsTo(CrmRequest::class, 'request_id');
    }

    public function customer()
    {
        return $this->belongsTo(Customer::class);
    }

    public function agent()
    {
        return $this->belongsTo(User::class, 'agent_id');
    }

    public static function levelFor(int $score): string
    {
        return match ($score) {
            5 => 'very_satisfied',
            4 => 'satisfied',
            3 => 'neutral',
            2 => 'dissatisfied',
            default => 'very_dissatisfied',
        };
    }
}
