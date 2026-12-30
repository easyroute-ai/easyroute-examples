# OpenAI-совместимый ИИ API в Ruby

[English version](README.md) · [Все примеры](../../README.ru.md)

Как спрашивать Claude, GPT, Gemini, DeepSeek и другие модели из Ruby через официальный [SDK OpenAI для Ruby](https://github.com/openai/openai-ruby). [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только адрес и ключ.

## Самый короткий вариант

```sh
bundle add openai
```

```ruby
require "openai"

client = OpenAI::Client.new(
  base_url: "https://api.easyroute.space/v1",
  api_key: ENV.fetch("EASYROUTE_API_KEY")
)

completion = client.chat.completions.create(
  model: "deepseek-v4.1-flash",
  messages: [{ role: "user", content: "What does an API gateway do?" }]
)

puts completion.choices.first.message.content
```

**Важно:** в этом коротком фрагменте действуют стандартные настройки повторов и сроков ожидания SDK. Для платных запросов используйте полный пример ниже, где автоматические повторы выключены и явно задан срок ожидания.

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models): поменяйте только `model`.

Пример в этой папке добавляет то, что нужно настоящей программе: сроки ожидания, понятные ошибки, проверку, что ответ пришёл целиком, и стоимость каждого запроса.

## Как запустить

Нужны Ruby 3.4 или новее и Bundler и [ключ EasyRoute](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
bundle install
bundle exec bin/ask "What does an API gateway do?"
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
| [client.rb](lib/easyroute/client.rb) | запрос, сроки, проверка ответа |
| [error.rb](lib/easyroute/error.rb) | коды ошибок и что можно повторять |
| [test_client.rb](test/test_client.rb) | тесты без сети |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, программа – через 30. Порядок важен: если программа сдастся первой, модель всё равно допишет ответ, и он спишется целиком.

По умолчанию SDK повторяет неудачный запрос ещё дважды. Ошибку 504 он не повторяет: слушает заголовок `X-Should-Retry` от EasyRoute. Не добавляйте заголовок `Idempotency-Key`: с ним SDK повторит запрос после тайм-аута, а для чата в EasyRoute это новый платный запрос. В примере повторы выключены: `max_retries: 0`.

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
bundle exec rake test
```

Тестам не нужен ключ, платных запросов они не делают. Проверяется сам запрос, токены и стоимость, а ещё то, что ни один отказ не повторяется.

Проверено 30 декабря 2026 года: Ruby 3.4 и 4.0, openai 1.21.0, на тестовом сервере, а не на живом API.

Держите ключ на сервере: со страницы сайта или из мобильного приложения его достанет любой.
