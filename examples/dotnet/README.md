# OpenAI-compatible AI API in C# and .NET

[Русская версия](README.ru.md) · [All examples](../../README.md)

Ask Claude, GPT, Gemini, DeepSeek and other models from C# / .NET with the official [OpenAI .NET SDK](https://github.com/openai/openai-dotnet). [EasyRoute](https://easyroute.space/go/github) accepts requests in the OpenAI format, so only the address and the key change.

## Shortest version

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

**Important:** this minimal snippet uses the SDK defaults for retries and timeouts. For paid requests, use the full example below with automatic retries disabled and an explicit request timeout.

Any chat model from the [catalog](https://easyroute.space/en/models) works: change only `model`.

The example in this folder adds what a real program needs: timeouts, clear errors, a check that the answer is complete, and the cost of every request.

## Run the example

You need .NET SDK 10 and an [EasyRoute key](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
dotnet run --project src/Ask -- "What does an API gateway do?"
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
| [Program.cs](src/Ask/Program.cs) | command line |
| [EasyRouteClient.cs](src/Ask/EasyRouteClient.cs) | request, timeouts, check of the answer |
| [EasyRouteException.cs](src/Ask/EasyRouteException.cs) | error codes and what can be repeated |
| [EasyRouteClientTests.cs](tests/Ask.Tests/EasyRouteClientTests.cs) | tests without a network |

## Timeouts and repeats

EasyRoute stops waiting for the model after 25 seconds, the program after 30. The order matters: if the program gives up first, the model still finishes the answer and it is charged in full.

**By default the SDK repeats a 504 three more times.** In our test one question turned into four requests, and EasyRoute charges for every interrupted attempt. The example turns repeats off with `RetryPolicy = new ClientRetryPolicy(maxRetries: 0)`.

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
dotnet test
```

The tests need no key and make no paid requests. They check the request itself, the tokens and the cost, and that no failure is repeated.

Checked on 30 December 2026 with .NET SDK 10.0, OpenAI 2.15.0 against a test server, not the live API.

Keep the key on the server: anyone can extract it from a web page or a mobile app.
