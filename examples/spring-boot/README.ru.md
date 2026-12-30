# OpenAI-совместимый ИИ API в Spring Boot

[English version](README.md) · [Все примеры](../../README.ru.md) · [Java без Spring](../java/README.ru.md)

Адрес, который кратко пересказывает текст с помощью Claude, GPT, Gemini, DeepSeek или другой модели. Работает на [Spring AI](https://github.com/spring-projects/spring-ai), а [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только настройки.

## Как подключить EasyRoute

Добавьте стартер (версию задаёт `spring-ai-bom`, см. [pom.xml](pom.xml)):

```xml
<dependency>
    <groupId>org.springframework.ai</groupId>
    <artifactId>spring-ai-starter-model-openai</artifactId>
</dependency>
```

Укажите адрес и ключ в `application.yaml`. Адрес должен кончаться на `/v1`:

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

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models).

## Как запустить

Нужны Java 21 или новее, Maven 3.9 и [ключ EasyRoute](https://easyroute.space/go/github).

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
{"summary": "Два коротких предложения."}
```

У адреса нет проверки входа, а каждый вызов стоит денег: закройте его до публикации. Запросы списываются с баланса: тариф платит только за программы для разработки и чат в кабинете.

## Что где лежит

| Файл | Что внутри |
| --- | --- |
| [application.yaml](src/main/resources/application.yaml) | адрес, ключ, модель, сроки |
| [SummaryController.java](src/main/java/space/easyroute/example/SummaryController.java) | адрес и проверка ответа |
| [AiErrorHandler.java](src/main/java/space/easyroute/example/AiErrorHandler.java) | ошибки для журнала и для посетителя |
| [CostLogging.java](src/main/java/space/easyroute/example/CostLogging.java) | стоимость каждого запроса в журнале |
| [SummaryControllerTest.java](src/test/java/space/easyroute/example/SummaryControllerTest.java) | тесты с локальным сервером |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, Spring AI – через 30. Порядок важен: если приложение сдастся первым, модель всё равно допишет ответ, и он спишется целиком. По умолчанию Spring AI ждёт 60 секунд и разрешает три повтора, поэтому пример задаёт оба значения сам.

Повторять можно только 429 `rate_limited` и 503, после паузы из `Retry-After`. Ошибку 504 не повторяйте: каждая прерванная попытка оплачивается.

## Стоимость

Spring AI сообщает токены, но не деньги. Перехватчик берёт стоимость из заголовков ответа и пишет её в журнал:

```text
EasyRoute request req_...: status 200, cost 0.000111 USD
```

## Тесты

```sh
mvn test
```

Тестам не нужен ключ, платных запросов они не делают. Проверено 30 декабря 2026 года: Spring Boot 4.2.1, Spring AI 2.1.1, Java 21 и 25, на тестовом сервере, а не на живом API.
