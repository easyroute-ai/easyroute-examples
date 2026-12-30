<?php

namespace Tests;

use App\Listeners\LogEasyRouteUsage;
use Illuminate\Http\Client\Events\ResponseReceived;
use Illuminate\Support\Facades\Event;
use Laravel\Ai\AiServiceProvider;
use Orchestra\Testbench\TestCase as Testbench;

/**
 * Boots a bare Laravel application with the files of this example.
 */
abstract class TestCase extends Testbench
{
    protected function getPackageProviders($app): array
    {
        return [AiServiceProvider::class];
    }

    protected function defineEnvironment($app): void
    {
        $app->make('config')->set('ai', require __DIR__.'/../config/ai.php');
        $app->make('config')->set('ai.providers.easyroute.key', 'test-key');
    }

    protected function defineRoutes($router): void
    {
        $router->prefix('api')->group(__DIR__.'/../routes/api.php');
    }

    protected function setUp(): void
    {
        parent::setUp();

        // A real application discovers the listener on its own.
        Event::listen(ResponseReceived::class, LogEasyRouteUsage::class);
    }
}
