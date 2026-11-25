<?php

namespace App\Http\Controllers\Api\Crm;

use App\Models\User;
use App\Services\Audit\AuditLogger;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;

class AuthController extends Controller
{
    use ApiResponse;

    public function login(Request $request, AuditLogger $audit): JsonResponse
    {
        $data = $request->validate([
            'email' => ['required', 'email'],
            'password' => ['required', 'string'],
        ]);

        /** @var User|null $user */
        $user = User::query()->where('email', $data['email'])->first();

        if (! $user || ! Hash::check($data['password'], $user->password) || $user->status !== 'active') {
            $audit->log('ورود ناموفق', 'کاربر', $data['email'], $request, ['email' => $data['email']], 'failed');

            return $this->fail('INVALID_CREDENTIALS', 'ایمیل یا گذرواژه نادرست است.', 401);
        }

        $user->last_login_at = now();
        $user->save();

        $token = $user->createToken('crm-panel', ['*'])->plainTextToken;
        $audit->log('ورود به پنل', 'کاربر', $user->name, $request);

        return $this->ok([
            'token' => $token,
            'user' => [
                'id' => $user->id,
                'name' => $user->name,
                'email' => $user->email,
                'role' => $user->role,
                'permissions' => $user->permissions(),
            ],
        ]);
    }

    public function me(Request $request): JsonResponse
    {
        /** @var User $user */
        $user = $request->user();

        return $this->ok([
            'id' => $user->id,
            'name' => $user->name,
            'email' => $user->email,
            'mobile' => $user->mobile,
            'role' => $user->role,
            'permissions' => $user->permissions(),
            'twofa_enabled' => (bool) $user->twofa_enabled,
        ]);
    }

    public function logout(Request $request, AuditLogger $audit): JsonResponse
    {
        $audit->log('خروج از پنل', 'کاربر', $request->user()?->name, $request);
        $request->user()?->currentAccessToken()?->delete();

        return $this->ok(['message' => 'با موفقیت خارج شدید.']);
    }
}
