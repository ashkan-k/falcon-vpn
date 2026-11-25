<?php

use Illuminate\Auth\AuthenticationException;
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Request;
use Symfony\Component\HttpKernel\Exception\NotFoundHttpException;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
        apiPrefix: 'api',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        $middleware->alias([
            'crm.perm' => \App\Http\Middleware\EnsureCrmPermission::class,
        ]);
        $middleware->prependToGroup('api', [
            \App\Http\Middleware\ForceJsonResponse::class,
        ]);
        $middleware->appendToGroup('api', [
            \Illuminate\Http\Middleware\HandleCors::class,
        ]);
        // مسیرهای API هرگز به صفحهٔ login وب ریدایرکت نمی‌شوند.
        $middleware->redirectGuestsTo(fn (Request $request) => $request->is('api/*') ? null : '/crm/login');
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        $envelope = function (string $code, string $message, int $status) {
            return response()->json([
                'success' => false,
                'data' => null,
                'meta' => ['request_id' => (string) str()->uuid()],
                'error' => ['code' => $code, 'message' => $message],
            ], $status);
        };

        $exceptions->render(function (AuthenticationException $e, Request $request) use ($envelope) {
            if ($request->is('api/*')) {
                return $envelope('UNAUTHENTICATED', 'نشست شما منقضی شد. لطفاً دوباره وارد شوید.', 401);
            }
        });

        $exceptions->render(function (NotFoundHttpException $e, Request $request) use ($envelope) {
            if ($request->is('api/*')) {
                return $envelope('NOT_FOUND', 'منبع درخواستشده یافت نشد.', 404);
            }
        });
    })->create();
