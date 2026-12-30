# OpenAI-compatible AI API in PHP

[Русская версия](README.ru.md) · [All examples](../../README.md)

Ask Claude, GPT, Gemini, DeepSeek and other models from PHP with the community library [openai-php/client](https://github.com/openai-php/client). [EasyRoute](https://easyroute.space/go/github) accepts requests in the OpenAI format, so only the address and the key change.

## Shortest version

```sh
composer require openai-php/client guzzlehttp/guzzle
```

```php
<?php

require 'vendor/autoload.php';

$client = OpenAI::factory()
    ->withBaseUri('https://api.easyroute.space/v1')
    ->withApiKey(getenv('EASYROUTE_API_KEY'))
    ->make();

$response = $client->chat()->create([
    'model' => 'deepseek-v4.1-flash',
    'messages' => [['role' => 'user', 'content' => 'What does an API gateway do?']],
]);

echo $response->choices[0]->message->content;
```

Any chat model from the [catalog](https://easyroute.space/en/models) works: change only `model`.

The example in this folder adds what a real program needs: timeouts, clear errors, a check that the answer is complete, and the cost of every request.

## Run the example

You need PHP 8.4 or newer and Composer and an [EasyRoute key](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
composer install
php bin/ask "What does an API gateway do?"
```

The answer goes to standard output, the tokens and the cost to standard error:

```text
An API gateway receives requests and passes them to the right service.
deepseek-v4.1-flash: 12 input + 5 output tokens, $0.000111
```

This is a paid request. Requests from your own programs are charged to the balance; plans cover only coding tools and the chat in the dashboard.

## What is where

| File | What is inside |
| --- | --- |
| [ask](bin/ask) | command line |
| [EasyRouteClient.php](src/EasyRouteClient.php) | request, timeouts, check of the answer |
| [EasyRouteException.php](src/EasyRouteException.php) | error codes and what can be repeated |
| [Answer.php](src/Answer.php) | answer, tokens and cost |
| [EasyRouteClientTest.php](tests/EasyRouteClientTest.php) | tests without a network |

## Timeouts and repeats

EasyRoute stops waiting for the model after 25 seconds, the program after 30. The order matters: if the program gives up first, the model still finishes the answer and it is charged in full.

The library does not repeat requests. It also drops the `usage.cost` field, so the example takes the cost from the `X-EasyRoute-Cost` header.

## Errors

| Response | What to do |
| --- | --- |
| 401 `invalid_api_key` | Check the key |
| 402 `insufficient_balance` | Top up the balance or lower the token limit |
| 429 `rate_limited`, `too_many_concurrent` | Repeat after the number of seconds in `Retry-After` |
| 429 `key_limit_reached` | Raise the limit of the key, repeating will not help |
| 503 `server_is_overloaded` | Repeat after a pause |
| 504 `deadline_exceeded` | Do not repeat automatically: the interrupted attempt is paid |

Make decisions by `code`: the text is for people and comes in the language of your account. The request ID in the error helps to find the request in the [log](https://easyroute.space/cabinet/requests). More: [errors](https://easyroute.space/en/docs/errors), [timeouts](https://easyroute.space/en/docs/timeouts).

## Tests

```sh
composer test
```

The tests need no key and make no paid requests. They check the request itself, the tokens and the cost, and that no failure is repeated.

Checked on 30 December 2026 with PHP 8.4 and 8.5, openai-php/client 0.22.0 against a test server, not the live API.

Keep the key on the server: anyone can extract it from a web page or a mobile app.
