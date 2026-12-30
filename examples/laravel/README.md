# OpenAI-compatible AI API in Laravel

[Русская версия](README.ru.md) · [All examples](../../README.md)

An endpoint that summarizes a text with Claude, GPT, Gemini, DeepSeek or another model. It uses the official [Laravel AI SDK](https://github.com/laravel/ai); [EasyRoute](https://easyroute.space/go/github) is connected as an OpenAI-compatible provider.

## Connect EasyRoute

```sh
composer require laravel/ai
```

Add the provider to `config/ai.php`:

```php
'easyroute' => [
    'driver' => 'openai-compatible',
    'url' => env('EASYROUTE_URL', 'https://api.easyroute.space/v1'),
    'key' => env('EASYROUTE_API_KEY'),

    // EasyRoute stops waiting for the model after 25 seconds. Keep the timeout of every agent
    // longer: a request abandoned by the client is still completed and charged in full.
    'headers' => ['X-EasyRoute-Timeout' => '25000'],

    'models' => [
        'text' => ['default' => 'deepseek-v4.1-flash'],
    ],
],
```

Put the [key](https://easyroute.space/go/github) into `.env`:

```dotenv
EASYROUTE_API_KEY=sk-er-...
```

Any chat model from the [catalog](https://easyroute.space/en/models) works.

## Add the example to your app

1. Run `php artisan install:api` if the app has no `routes/api.php` yet.
2. Copy the `app` folder and the route from `routes/api.php`.
3. Start the app with `php artisan serve` and send a text:

```sh
curl http://localhost:8000/api/summaries \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -d '{"text": "Long text to summarize"}'
```

```json
{"summary": "Two short sentences."}
```

The endpoint has no authentication and every call costs money: protect it before publishing. Requests are charged to the balance; plans cover only coding tools and the chat in the dashboard.

## What is where

| File | What is inside |
| --- | --- |
| [ai.php](config/ai.php) | address, key, model, server timeout |
| [Summarizer.php](app/Ai/Agents/Summarizer.php) | agent: instructions, token limit, timeout |
| [SummaryController.php](app/Http/Controllers/SummaryController.php) | endpoint and errors for the visitor |
| [LogEasyRouteUsage.php](app/Listeners/LogEasyRouteUsage.php) | cost of every request in the log |
| [SummaryTest.php](tests/SummaryTest.php) | tests without a network |

## Timeouts and repeats

EasyRoute stops waiting for the model after 25 seconds, Laravel after 30. The order matters: if Laravel gives up first, the model still finishes the answer and it is charged in full. If you raise the timeout of an agent, raise the header in `config/ai.php` too.

Laravel AI repeats a refused request (429 or 503) once if EasyRoute asks to wait up to 10 seconds. This is free. A 504 is not repeated: the interrupted attempt is paid. In a queued job keep `$tries = 1` for the same reason.

## Cost

Laravel AI reports tokens but not money. The listener reads the cost from the response and writes it to the log:

```text
EasyRoute request {"request_id":"req_...","status":200,"error":null,"cost_usd":0.000111}
```

## Tests

```sh
composer install
composer test
```

The tests need no key and make no paid requests. Checked on 30 December 2026 with Laravel 13.50, Laravel AI 1.7.0, PHP 8.4 and 8.5 against a test server, not the live API.
