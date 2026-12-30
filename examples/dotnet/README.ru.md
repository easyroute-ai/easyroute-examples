# OpenAI-совместимый ИИ API в C# и .NET

[English version](README.md) · [Все примеры](../../README.ru.md)

Как спрашивать Claude, GPT, Gemini, DeepSeek и другие модели из C# / .NET через официальный [SDK OpenAI для .NET](https://github.com/openai/openai-dotnet). [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только адрес и ключ.

## Самый короткий вариант

```sh
dotnet add package OpenAI
```

```csharp
using System.ClientModel;
using OpenAI;
using OpenAI.Chat;

var client = new ChatClient(
    model: "deepseek-v4.1-flash",
    credential: new ApiKeyCredential(Environment.GetEnvironmentVariable("EASYROUTE_API_KEY")!),
    options: new OpenAIClientOptions { Endpoint = new Uri("https://api.easyroute.space/v1") });

ChatCompletion completion = await client.CompleteChatAsync("What does an API gateway do?");

Console.WriteLine(completion.Content[0].Text);
```

**Важно:** в этом коротком фрагменте действуют стандартные настройки повторов и сроков ожидания SDK. Для платных запросов используйте полный пример ниже, где автоматические повторы выключены и явно задан срок ожидания.

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models): поменяйте только `model`.

Пример в этой папке добавляет то, что нужно настоящей программе: сроки ожидания, понятные ошибки, проверку, что ответ пришёл целиком, и стоимость каждого запроса.

## Как запустить

Нужны .NET SDK 10 и [ключ EasyRoute](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
dotnet run --project src/Ask -- "What does an API gateway do?"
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
| [Program.cs](src/Ask/Program.cs) | командная строка |
| [EasyRouteClient.cs](src/Ask/EasyRouteClient.cs) | запрос, сроки, проверка ответа |
| [EasyRouteException.cs](src/Ask/EasyRouteException.cs) | коды ошибок и что можно повторять |
| [EasyRouteClientTests.cs](tests/Ask.Tests/EasyRouteClientTests.cs) | тесты без сети |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, программа – через 30. Порядок важен: если программа сдастся первой, модель всё равно допишет ответ, и он спишется целиком.

**По умолчанию SDK повторяет ошибку 504 ещё три раза.** В нашей проверке один вопрос превратился в четыре запроса, а каждая прерванная попытка оплачивается. В примере повторы выключены: `RetryPolicy = new ClientRetryPolicy(maxRetries: 0)`.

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
dotnet test
```

Тестам не нужен ключ, платных запросов они не делают. Проверяется сам запрос, токены и стоимость, а ещё то, что ни один отказ не повторяется.

Проверено 30 декабря 2026 года: .NET SDK 10.0, OpenAI 2.15.0, на тестовом сервере, а не на живом API.

Держите ключ на сервере: со страницы сайта или из мобильного приложения его достанет любой.
