<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * همهٔ درخواست‌های API را JSON در نظر می‌گیرد تا در حالت عدم احراز هویت،
 * به‌جای ریدایرکت به route('login') پاسخ ۴۰۱ استاندارد برگردد.
 */
class ForceJsonResponse
{
    public function handle(Request $request, Closure $next): Response
    {
        $request->headers->set('Accept', 'application/json');

        return $next($request);
    }
}
