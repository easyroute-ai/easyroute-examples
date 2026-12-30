<?php

namespace App\Listeners;

use Illuminate\Http\Client\Events\ResponseReceived;
use Illuminate\Support\Facades\Log;

/**
 * Laravel AI reports tokens but not money, so the cost is taken from the HTTP response.
 */
class LogEasyRouteUsage
{
    public function handle(ResponseReceived $event): void
    {
        if (! str_starts_with($event->request->url(), config()->string('ai.providers.easyroute.url'))) {
            return;
        }

        $usage = $event->response->json('usage') ?? $event->response->json('error.usage');

        Log::info('EasyRoute request', [
            'request_id' => $event->response->header('X-Request-Id'),
            'status' => $event->response->status(),
            'error' => $event->response->json('error.code'),
            'cost_usd' => data_get($usage, 'cost'),
        ]);
    }
}
