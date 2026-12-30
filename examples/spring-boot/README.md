# OpenAI-compatible AI API in Spring Boot

[Русская версия](README.ru.md) · [All examples](../../README.md) · [Plain Java](../java/README.md)

An endpoint that summarizes a text with Claude, GPT, Gemini, DeepSeek or another model. It uses [Spring AI](https://github.com/spring-projects/spring-ai); [EasyRoute](https://easyroute.space/go/github) accepts requests in the OpenAI format, so only the settings change.

## Connect EasyRoute

Add the starter (the version comes from `spring-ai-bom`, see [pom.xml](pom.xml)):

```xml
<dependency>
    <groupId>org.springframework.ai</groupId>
    <artifactId>spring-ai-starter-model-openai</artifactId>
</dependency>
```

Set the address and the key in `application.yaml`. The address must end with `/v1`:

```yaml
spring:
  application:
    name: easyroute-example
  ai:
    openai:
      base-url: https://api.easyroute.space/v1
      api-key: ${EASYROUTE_API_KEY}
      # Spring AI repeats failed requests three times by default, and a repeated timeout is paid again.
      max-retries: 0
      # EasyRoute stops waiting for the model after 25 seconds. The client waits a little longer:
      # a request abandoned by the client is still completed by the model and charged in full.
      timeout: 30s
      custom-headers:
        X-EasyRoute-Timeout: "25000"
      chat:
        model: deepseek-v4.1-flash
        max-tokens: 512
```

Any chat model from the [catalog](https://easyroute.space/en/models) works.

## Run the example

You need Java 21 or newer, Maven 3.9 and an [EasyRoute key](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
mvn spring-boot:run
```

```sh
curl http://localhost:8080/api/summaries \
  -H "Accept: application/json" -H "Content-Type: application/json" \
  -d '{"text": "Long text to summarize"}'
```

```json
{"summary": "Two short sentences."}
```

The endpoint has no authentication and every call costs money: protect it before publishing. Requests are charged to the balance; plans cover only coding tools and the chat in the dashboard.

## What is where

| File | What is inside |
| --- | --- |
| [application.yaml](src/main/resources/application.yaml) | address, key, model, timeouts |
| [SummaryController.java](src/main/java/space/easyroute/example/SummaryController.java) | endpoint and check of the answer |
| [AiErrorHandler.java](src/main/java/space/easyroute/example/AiErrorHandler.java) | errors for the log and for the visitor |
| [CostLogging.java](src/main/java/space/easyroute/example/CostLogging.java) | cost of every request in the log |
| [SummaryControllerTest.java](src/test/java/space/easyroute/example/SummaryControllerTest.java) | tests with a local server |

## Timeouts and repeats

EasyRoute stops waiting for the model after 25 seconds, Spring AI after 30. The order matters: if the app gives up first, the model still finishes the answer and it is charged in full. By default Spring AI waits 60 seconds and allows three repeats, so the example sets both values itself.

Repeat only 429 `rate_limited` and 503, after the pause from `Retry-After`. Do not repeat a 504: every interrupted attempt is paid.

## Cost

Spring AI reports tokens but not money. The interceptor reads the cost from the response headers and writes it to the log:

```text
EasyRoute request req_...: status 200, cost 0.000111 USD
```

## Tests

```sh
mvn test
```

The tests need no key and make no paid requests. Checked on 30 December 2026 with Spring Boot 4.2.1, Spring AI 2.1.1, Java 21 and 25 against a test server, not the live API.
