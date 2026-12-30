# OpenAI-совместимый ИИ API в Java

[English version](README.md) · [Все примеры](../../README.ru.md)

Как спрашивать Claude, GPT, Gemini, DeepSeek и другие модели из Java через официальный [SDK OpenAI для Java](https://github.com/openai/openai-java). [EasyRoute](https://easyroute.space/go/github) принимает запросы в формате OpenAI, поэтому меняются только адрес и ключ.

## Самый короткий вариант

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

**Важно:** в этом коротком фрагменте действуют стандартные настройки повторов и сроков ожидания SDK. Для платных запросов используйте полный пример ниже, где автоматические повторы выключены и явно задан срок ожидания.

Подойдёт любая модель для чата из [каталога](https://easyroute.space/models): поменяйте только `model`.

Пример в этой папке добавляет то, что нужно настоящей программе: сроки ожидания, понятные ошибки, проверку, что ответ пришёл целиком, и стоимость каждого запроса.

## Как запустить

Нужны Java 21 или новее и Maven 3.9 и [ключ EasyRoute](https://easyroute.space/go/github).

```sh
export EASYROUTE_API_KEY="sk-er-..."
mvn -q compile exec:java -Dexec.args="What does an API gateway do?"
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
| [Ask.java](src/main/java/space/easyroute/example/Ask.java) | командная строка |
| [EasyRouteClient.java](src/main/java/space/easyroute/example/EasyRouteClient.java) | запрос, сроки, проверка ответа |
| [ApiError.java](src/main/java/space/easyroute/example/ApiError.java) | коды ошибок и что можно повторять |
| [EasyRouteClientTest.java](src/test/java/space/easyroute/example/EasyRouteClientTest.java) | тесты с локальным сервером |

## Сроки и повторы

EasyRoute перестаёт ждать модель через 25 секунд, программа – через 30. Порядок важен: если программа сдастся первой, модель всё равно допишет ответ, и он спишется целиком.

По умолчанию SDK повторяет неудачный запрос ещё дважды. Ошибку 504 он не повторяет: слушает заголовок `X-Should-Retry` от EasyRoute. А вот запрос после обрыва связи повторит. В примере повторы выключены: `.maxRetries(0)`.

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
mvn test
```

Тестам не нужен ключ, платных запросов они не делают. Проверяется сам запрос, токены и стоимость, а ещё то, что ни один отказ не повторяется.

Проверено 30 декабря 2026 года: Java 21 и 25, openai-java 5.12.1, на тестовом сервере, а не на живом API.

Держите ключ на сервере: со страницы сайта или из мобильного приложения его достанет любой.
