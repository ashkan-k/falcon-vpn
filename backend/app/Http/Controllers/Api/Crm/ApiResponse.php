<?php

namespace App\Http\Controllers\Api\Crm;

use Illuminate\Http\JsonResponse;

trait ApiResponse
{
    protected function ok(mixed $data, int $status = 200): JsonResponse
    {
        return response()->json([
            'success' => true,
            'data' => $data,
            'meta' => [
                'request_id' => request()->header('X-Request-ID') ?: (string) str()->uuid(),
            ],
            'error' => null,
        ], $status);
    }

    protected function fail(string $code, string $message, int $status = 400): JsonResponse
    {
        return response()->json([
            'success' => false,
            'data' => null,
            'meta' => [
                'request_id' => request()->header('X-Request-ID') ?: (string) str()->uuid(),
            ],
            'error' => [
                'code' => $code,
                'message' => $message,
            ],
        ], $status);
    }
}
