# OpenAI-compatible AI API in Rust

[Русская версия](README.ru.md) · [All examples](../../README.md)

Ask Claude, GPT, Gemini, DeepSeek and other models from Rust with the HTTP client [reqwest](https://github.com/seanmonstar/reqwest). [EasyRoute](https://easyroute.space/go/github) accepts requests in the OpenAI format, so only the address and the key change.

## Shortest version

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

Any chat model from the [catalog](https://easyroute.space/en/models) works: change only `model`.

The example in this folder adds what a real program needs: timeouts, clear errors, a check that the answer is complete, and the cost of every request.

## Run the example

You need stable Rust with Cargo and an [EasyRoute key](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
cargo run -- "What does an API gateway do?"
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
| [main.rs](src/main.rs) | command line |
| [lib.rs](src/lib.rs) | request and timeouts |
| [protocol.rs](src/protocol.rs) | request format and check of the answer |
| [error.rs](src/error.rs) | error codes and what can be repeated |
| [ask.rs](tests/ask.rs) | tests with a local server |

## Timeouts and repeats

EasyRoute stops waiting for the model after 25 seconds, the program after 30. The order matters: if the program gives up first, the model still finishes the answer and it is charged in full.

`reqwest` does not repeat failed API calls. The popular [async-openai](https://github.com/64bit/async-openai) library also works with EasyRoute, but it repeats a 504: in our test one question turned into four requests.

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
cargo test
```

The tests need no key and make no paid requests. They check the request itself, the tokens and the cost, and that no failure is repeated.

Checked on 30 December 2026 with Rust 1.101, reqwest 0.13.6 against a test server, not the live API.

Keep the key on the server: anyone can extract it from a web page or a mobile app.
