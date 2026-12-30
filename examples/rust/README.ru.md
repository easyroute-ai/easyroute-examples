# OpenAI-совместимый ИИ API в Rust

[English version](README.md) · [Все примеры](../../README.ru.md)

Как спрашивать Claude, GPT, Gemini, DeepSeek и другие модели из Rust через HTTP-клиент [reqwest](https://github.com/seanmonstar/reqwest). [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только адрес и ключ.

## Самый короткий вариант

```sh
cargo add reqwest --features json
cargo add serde_json
cargo add tokio --features macros,rt-multi-thread
```

```rust
use serde_json::{Value, json};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let response: Value = reqwest::Client::new()
        .post("https://api.easyroute.space/v1/chat/completions")
        .bearer_auth(std::env::var("EASYROUTE_API_KEY")?)
        .json(&json!({
            "model": "deepseek-v4.1-flash",
            "messages": [{ "role": "user", "content": "What does an API gateway do?" }],
        }))
        .send()
        .await?
        .error_for_status()?
        .json()
        .await?;

    let answer = &response["choices"][0]["message"]["content"];
    println!("{}", answer.as_str().unwrap_or_default());
    Ok(())
}
```

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models): поменяйте только `model`.

Пример в этой папке добавляет то, что нужно настоящей программе: сроки ожидания, понятные ошибки, проверку, что ответ пришёл целиком, и стоимость каждого запроса.

## Как запустить

Нужны стабильная версия Rust с Cargo и [ключ EasyRoute](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
cargo run -- "What does an API gateway do?"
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
| [main.rs](src/main.rs) | командная строка |
| [lib.rs](src/lib.rs) | запрос и сроки |
| [protocol.rs](src/protocol.rs) | формат запроса и проверка ответа |
| [error.rs](src/error.rs) | коды ошибок и что можно повторять |
| [ask.rs](tests/ask.rs) | тесты с локальным сервером |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, программа – через 30. Порядок важен: если программа сдастся первой, модель всё равно допишет ответ, и он спишется целиком.

`reqwest` не повторяет отказы API. С EasyRoute работает и популярная библиотека [async-openai](https://github.com/64bit/async-openai), но она повторяет ошибку 504: в нашей проверке один вопрос превратился в четыре запроса.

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
cargo test
```

Тестам не нужен ключ, платных запросов они не делают. Проверяется сам запрос, токены и стоимость, а ещё то, что ни один отказ не повторяется.

Проверено 30 декабря 2026 года: Rust 1.101, reqwest 0.13.6, на тестовом сервере, а не на живом API.

Держите ключ на сервере: со страницы сайта или из мобильного приложения его достанет любой.
