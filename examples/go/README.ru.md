# OpenAI-совместимый ИИ API в Go (Golang)

[English version](README.md) · [Все примеры](../../README.ru.md)

Как спрашивать Claude, GPT, Gemini, DeepSeek и другие модели из Go через официальный [SDK OpenAI для Go](https://github.com/openai/openai-go). [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только адрес и ключ.

## Самый короткий вариант

```sh
go get github.com/openai/openai-go/v4
```

```go
package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"github.com/openai/openai-go/v4"
	"github.com/openai/openai-go/v4/option"
)

func main() {
	client := openai.NewClient(
		option.WithBaseURL("https://api.easyroute.space/v1"),
		option.WithAPIKey(os.Getenv("EASYROUTE_API_KEY")),
	)

	completion, err := client.Chat.Completions.New(context.Background(), openai.ChatCompletionNewParams{
		Model:    "deepseek-v4.1-flash",
		Messages: []openai.ChatCompletionMessageParamUnion{openai.UserMessage("What does an API gateway do?")},
	})
	if err != nil {
		log.Fatal(err)
	}

	fmt.Println(completion.Choices[0].Message.Content)
}
```

**Важно:** в этом коротком фрагменте действуют стандартные настройки повторов и сроков ожидания SDK. Для платных запросов используйте полный пример ниже, где автоматические повторы выключены и явно задан срок ожидания.

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models): поменяйте только `model`.

Пример в этой папке добавляет то, что нужно настоящей программе: сроки ожидания, понятные ошибки, проверку, что ответ пришёл целиком, и стоимость каждого запроса.

## Как запустить

Нужны Go 1.26 или новее и [ключ EasyRoute](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
go run . "What does an API gateway do?"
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
| [main.go](main.go) | командная строка |
| [client.go](easyroute/client.go) | запрос, сроки, проверка ответа |
| [error.go](easyroute/error.go) | коды ошибок и что можно повторять |
| [cost.go](easyroute/cost.go) | стоимость запроса |
| [client_test.go](easyroute/client_test.go) | тесты с локальным сервером |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, программа – через 30. Порядок важен: если программа сдастся первой, модель всё равно допишет ответ, и он спишется целиком.

По умолчанию SDK повторяет неудачный запрос ещё дважды. Ошибку 504 он не повторяет: слушает заголовок `X-Should-Retry` от EasyRoute. А вот запрос после обрыва связи повторит. В примере повторы выключены: `option.WithMaxRetries(0)`.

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
go test ./...
```

Тестам не нужен ключ, платных запросов они не делают. Проверяется сам запрос, токены и стоимость, а ещё то, что ни один отказ не повторяется.

Проверено 30 декабря 2026 года: Go 1.26.5, openai-go 4.16.1, на тестовом сервере, а не на живом API.

Держите ключ на сервере: со страницы сайта или из мобильного приложения его достанет любой.
