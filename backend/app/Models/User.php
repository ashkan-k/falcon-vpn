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
            'permission_overrides' => 'array',
            'totp_confirmed_at' => 'datetime',
            'last_login_at' => 'datetime',
        ];
    }

    /** ماژول‌های قابل واگذاری */
    public const MODULES = ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'ivr', 'surveys', 'reports', 'kpi', 'knowledge', 'workforce', 'outsourcing', 'users', 'audit', 'retention', 'integrations', 'settings', 'compliance'];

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
     * ماتریس دسترسی — بند ۱-۵-۱-۷ و ۵-۲-۳ الزامات شاپرک.
     * اگر برای کاربر مجوز اختصاصی ثبت شده باشد، همان ملاک است؛ در غیر این صورت مجوز نقش.
     */
    public function permissions(): array
    {
        $override = $this->permission_overrides;
        if (is_array($override) && count($override) > 0) {
            if (in_array('*', $override, true)) {
                return ['*'];
            }

            return array_values(array_intersect(self::MODULES, $override));
        }

        return $this->rolePermissions();
    }

    /** مجوزهای پیش‌فرض نقش (قابل بازگردانی از پنل) */
    public function rolePermissions(): array
    {
        $all = self::MODULES;

        return match ($this->role) {
            'super_admin' => ['*'],
            'crm_manager' => $all,
            'supervisor' => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'ivr', 'surveys', 'reports', 'kpi', 'knowledge', 'workforce', 'aml', 'compliance'],
            'qa' => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'reports', 'kpi', 'knowledge', 'aml', 'compliance'],
            'auditor' => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'reports', 'kpi', 'audit', 'compliance', 'retention', 'outsourcing', 'aml'],
            default => ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'knowledge', 'compliance'],
        };
    }

    /** آیا مجوز اختصاصی دارد؟ */
    public function hasCustomPermissions(): bool
    {
        return is_array($this->permission_overrides) && count($this->permission_overrides) > 0;
    }

    public function canAccess(string $module): bool
    {
        $permissions = $this->permissions();

        return in_array('*', $permissions, true) || in_array($module, $permissions, true);
    }
}
