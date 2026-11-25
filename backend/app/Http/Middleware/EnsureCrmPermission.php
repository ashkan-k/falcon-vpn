<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * سطوح دسترسی ماژولمحور — بند ۱-۵-۱-۷ و ۵-۲-۳ الزامات شاپرک
 */
class EnsureCrmPermission
{
    public function handle(Request $request, Closure $next, string $module): Response
    {
        $user = $request->user();

        if (! $user || ! $user->canAccess($module)) {
            return response()->json([
                'success' => false,
                'data' => null,
                'meta' => ['request_id' => (string) str()->uuid()],
                'error' => [
                    'code' => 'FORBIDDEN',
                    'message' => 'شما دسترسی به این ماژول را ندارید.',
                ],
            ], 403);
        }

        return $next($request);
    }
}
