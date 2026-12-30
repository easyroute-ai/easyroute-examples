# OpenAI-compatible AI API in Java

[Русская версия](README.ru.md) · [All examples](../../README.md)

Ask Claude, GPT, Gemini, DeepSeek and other models from Java with the official [OpenAI Java SDK](https://github.com/openai/openai-java). [EasyRoute](https://easyroute.space/go/github) accepts requests in the OpenAI format, so only the address and the key change.

## Shortest version

```xml
<dependency>
    <groupId>com.openai</groupId>
    <artifactId>openai-java</artifactId>
    <version>5.12.1</version>
</dependency>
```

```java
import com.openai.client.OpenAIClient;
import com.openai.client.okhttp.OpenAIOkHttpClient;
import com.openai.models.chat.completions.ChatCompletion;
import com.openai.models.chat.completions.ChatCompletionCreateParams;

public class Snippet {

    public static void main(String[] args) {
        OpenAIClient client = OpenAIOkHttpClient.builder()
                .baseUrl("https://api.easyroute.space/v1")
                .apiKey(System.getenv("EASYROUTE_API_KEY"))
                .build();

        ChatCompletion completion = client.chat().completions().create(ChatCompletionCreateParams.builder()
                .model("deepseek-v4.1-flash")
                .addUserMessage("What does an API gateway do?")
                .build());

        completion.choicesOrThrow().getFirst().message().flatMap(m -> m.content()).ifPresent(System.out::println);
    }
}
```

**Important:** this minimal snippet uses the SDK defaults for retries and timeouts. For paid requests, use the full example below with automatic retries disabled and an explicit request timeout.

Any chat model from the [catalog](https://easyroute.space/en/models) works: change only `model`.

The example in this folder adds what a real program needs: timeouts, clear errors, a check that the answer is complete, and the cost of every request.

## Run the example

You need Java 21 or newer and Maven 3.9 and an [EasyRoute key](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
mvn -q compile exec:java -Dexec.args="What does an API gateway do?"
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
| [Ask.java](src/main/java/space/easyroute/example/Ask.java) | command line |
| [EasyRouteClient.java](src/main/java/space/easyroute/example/EasyRouteClient.java) | request, timeouts, check of the answer |
| [ApiError.java](src/main/java/space/easyroute/example/ApiError.java) | error codes and what can be repeated |
| [EasyRouteClientTest.java](src/test/java/space/easyroute/example/EasyRouteClientTest.java) | tests with a local server |

## Timeouts and repeats

EasyRoute stops waiting for the model after 25 seconds, the program after 30. The order matters: if the program gives up first, the model still finishes the answer and it is charged in full.

By default the SDK repeats a failed request twice. It does not repeat a 504, because it follows the `X-Should-Retry` header of EasyRoute, but it does repeat a request after a lost connection. The example turns repeats off with `.maxRetries(0)`.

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
mvn test
```

The tests need no key and make no paid requests. They check the request itself, the tokens and the cost, and that no failure is repeated.

Checked on 30 December 2026 with Java 21 and 25, openai-java 5.12.1 against a test server, not the live API.

Keep the key on the server: anyone can extract it from a web page or a mobile app.
