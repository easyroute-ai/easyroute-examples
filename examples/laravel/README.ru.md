# OpenAI-совместимый ИИ API в Laravel

[English version](README.md) · [Все примеры](../../README.ru.md)

Адрес, который кратко пересказывает текст с помощью Claude, GPT, Gemini, DeepSeek или другой модели. Работает на официальном [Laravel AI SDK](https://github.com/laravel/ai), а [EasyRoute](https://easyroute.space/go/github) подключён как OpenAI-совместимый провайдер.

## Как подключить EasyRoute

```sh
composer require laravel/ai
```

Добавьте провайдера в `config/ai.php`:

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

Положите [ключ](https://easyroute.space/go/github) в `.env`:

```dotenv
EASYROUTE_API_KEY=sk-er-...
```

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models).

## Как добавить пример в своё приложение

1. Выполните `php artisan install:api`, если в приложении ещё нет `routes/api.php`.
2. Скопируйте папку `app` и маршрут из `routes/api.php`.
3. Запустите приложение командой `php artisan serve` и отправьте текст:

```sh
curl http://localhost:8000/api/summaries \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -d '{"text": "Long text to summarize"}'
```

```json
{"summary": "Два коротких предложения."}
```

У адреса нет проверки входа, а каждый вызов стоит денег: закройте его до публикации. Запросы списываются с баланса: тариф платит только за программы для разработки и чат в кабинете.

## Что где лежит

| Файл | Что внутри |
| --- | --- |
| [ai.php](config/ai.php) | адрес, ключ, модель, срок на сервере |
| [Summarizer.php](app/Ai/Agents/Summarizer.php) | агент: задание, предел токенов, срок |
| [SummaryController.php](app/Http/Controllers/SummaryController.php) | адрес и ошибки для посетителя |
| [LogEasyRouteUsage.php](app/Listeners/LogEasyRouteUsage.php) | стоимость каждого запроса в журнале |
| [SummaryTest.php](tests/SummaryTest.php) | тесты без сети |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, Laravel – через 30. Порядок важен: если Laravel сдастся первым, модель всё равно допишет ответ, и он спишется целиком. Увеличиваете срок агента – увеличьте и заголовок в `config/ai.php`.

Laravel AI один раз повторяет отклонённый запрос (429 или 503), если EasyRoute просит подождать не больше 10 секунд. Это бесплатно. Ошибку 504 он не повторяет: прерванная попытка оплачивается. По той же причине в задаче для очереди оставляйте `$tries = 1`.

## Стоимость

Laravel AI сообщает токены, но не деньги. Слушатель берёт стоимость из ответа и пишет её в журнал:

```text
EasyRoute request {"request_id":"req_...","status":200,"error":null,"cost_usd":0.000111}
```

## Тесты

```sh
composer install
composer test
```

Тестам не нужен ключ, платных запросов они не делают. Проверено 30 декабря 2026 года: Laravel 13.50, Laravel AI 1.7.0, PHP 8.4 и 8.5, на тестовом сервере, а не на живом API.
