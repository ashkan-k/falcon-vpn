<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;
use Laravel\Sanctum\HasApiTokens;

class User extends Authenticatable
{
    use HasApiTokens, HasFactory, Notifiable;

    protected $guarded = [];

    protected $hidden = ['password', 'remember_token', 'totp_secret'];

    protected function casts(): array
    {
        return [
            'password' => 'hashed',
            'twofa_enabled' => 'boolean',
            'totp_confirmed_at' => 'datetime',
            'last_login_at' => 'datetime',
        ];
    }

    public function customers()
    {
        return $this->hasMany(Customer::class, 'owner_id');
    }

    public function assignedRequests()
    {
        return $this->hasMany(CrmRequest::class, 'assignee_id');
    }

    public function calls()
    {
        return $this->hasMany(Call::class, 'agent_id');
    }

    /**
     * ماتریس دسترسی بر اساس نقش — بند ۱-۵-۱-۷ و ۵-۲-۳ الزامات شاپرک
     */
    public function permissions(): array
    {
        $all = ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'ivr', 'surveys', 'reports', 'kpi', 'users', 'audit', 'settings', 'compliance', 'retention', 'knowledge', 'workforce', 'outsourcing', 'aml'];

        return match ($this->role) {
            'super_admin' => ['*'],
            'crm_manager' => $all,
            'supervisor' => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'ivr', 'surveys', 'reports', 'kpi', 'knowledge', 'workforce', 'aml', 'compliance'],
            'qa' => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'reports', 'kpi', 'knowledge', 'aml', 'compliance'],
            'auditor' => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'reports', 'kpi', 'audit', 'compliance', 'retention', 'outsourcing', 'aml'],
            default => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'knowledge', 'compliance'],
        };
    }

    public function canAccess(string $module): bool
    {
        $permissions = $this->permissions();

        return in_array('*', $permissions, true) || in_array($module, $permissions, true);
    }
}
