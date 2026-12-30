# OpenAI-совместимый ИИ API в PHP

[English version](README.md) · [Все примеры](../../README.ru.md)

Как спрашивать Claude, GPT, Gemini, DeepSeek и другие модели из PHP через библиотеку сообщества [openai-php/client](https://github.com/openai-php/client). [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только адрес и ключ.

## Самый короткий вариант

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

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models): поменяйте только `model`.

Пример в этой папке добавляет то, что нужно настоящей программе: сроки ожидания, понятные ошибки, проверку, что ответ пришёл целиком, и стоимость каждого запроса.

## Как запустить

Нужны PHP 8.4 или новее и Composer и [ключ EasyRoute](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
composer install
php bin/ask "What does an API gateway do?"
```

Ответ выводится в стандартный вывод, токены и стоимость – в поток ошибок:

```text
An API gateway receives requests and passes them to the right service.
deepseek-v4.1-flash: 12 input + 5 output tokens, $0.000111
```

Это платный запрос. Запросы из своих программ списываются с баланса: тариф платит только за программы для разработки и чат в кабинете.

## Что где лежит

| Файл | Что внутри |
| --- | --- |
| [ask](bin/ask) | командная строка |
| [EasyRouteClient.php](src/EasyRouteClient.php) | запрос, сроки, проверка ответа |
| [EasyRouteException.php](src/EasyRouteException.php) | коды ошибок и что можно повторять |
| [Answer.php](src/Answer.php) | ответ, токены и стоимость |
| [EasyRouteClientTest.php](tests/EasyRouteClientTest.php) | тесты без сети |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, программа – через 30. Порядок важен: если программа сдастся первой, модель всё равно допишет ответ, и он спишется целиком.

Библиотека сама ничего не повторяет. Ещё она теряет поле `usage.cost`, поэтому стоимость пример берёт из заголовка `X-EasyRoute-Cost`.

## Ошибки

| Ответ | Что делать |
| --- | --- |
| 401 `invalid_api_key` | Проверить ключ |
| 402 `insufficient_balance` | Пополнить баланс или уменьшить предел токенов |
| 429 `rate_limited`, `too_many_concurrent` | Повторить через столько секунд, сколько указано в `Retry-After` |
| 429 `key_limit_reached` | Поднять лимит ключа, повтор не поможет |
| 503 `server_is_overloaded` | Повторить после паузы |
| 504 `deadline_exceeded` | Не повторять автоматически: прерванная попытка оплачивается |

Решение принимайте по `code`: текст написан для людей и приходит на языке вашего кабинета. По номеру запроса из ошибки он находится в [журнале](https://easyroute.space/cabinet/requests). Подробнее: [ошибки](https://easyroute.space/docs/errors), [сроки](https://easyroute.space/docs/timeouts).

## Тесты

```sh
composer test
```

Тестам не нужен ключ, платных запросов они не делают. Проверяется сам запрос, токены и стоимость, а ещё то, что ни один отказ не повторяется.

Проверено 30 декабря 2026 года: PHP 8.4 и 8.5, openai-php/client 0.22.0, на тестовом сервере, а не на живом API.

Держите ключ на сервере: со страницы сайта или из мобильного приложения его достанет любой.
