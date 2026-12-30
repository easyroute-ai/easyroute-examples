package space.easyroute.example;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.time.Duration;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import space.easyroute.example.FakeApi.Request;
import space.easyroute.example.FakeApi.Response;

class EasyRouteClientTest {

    @Test
    void sendsTheDocumentedRequest() throws Exception {
        try (FakeApi api = new FakeApi(new Response(200, answerBody("It routes API calls.", "stop")));
                EasyRouteClient client = api.client()) {
            client.ask("What is a gateway?");

            assertEquals(1, api.requests().size());
            Request request = api.requests().getFirst();
            assertEquals("POST", request.method());
            assertEquals("/v1/chat/completions", request.path());
            assertEquals("Bearer test-key", request.headers().getFirst("Authorization"));
            assertEquals("25000", request.headers().getFirst("X-EasyRoute-Timeout"));

            JsonNode body = new ObjectMapper().readTree(request.body());
            assertEquals("deepseek-v4.1-flash", body.path("model").asText());
            assertEquals(512, body.path("max_completion_tokens").asInt());
            assertEquals(1, body.path("messages").size());
            assertEquals("user", body.at("/messages/0/role").asText());
            assertEquals("What is a gateway?", body.at("/messages/0/content").asText());
        }
    }

    @Test
    void returnsTheAnswerWithTokensAndCost() throws Exception {
        String body = answerBody("It routes API calls.", "stop");

        try (FakeApi api = new FakeApi(new Response(200, body, "0.000111", Duration.ZERO));
                EasyRouteClient client = api.client()) {
            Answer expected = new Answer(
                    "It routes API calls.", "deepseek-v4.1-flash", 12, 5, Optional.of(new BigDecimal("0.000111")));

            assertEquals(expected, client.ask("Hi"));
        }
    }

    @Test
    void missingCostIsUnknownRatherThanZero() throws Exception {
        try (FakeApi api = new FakeApi(new Response(200, answerBody("Hello.", "stop")));
                EasyRouteClient client = api.client()) {
            assertEquals(Optional.empty(), client.ask("Hi").costUsd());
        }
    }

    @ParameterizedTest
    @CsvSource({
        "It routes, length, 'The answer is incomplete, finish reason: length.'",
        "' ',       stop,   The model returned an empty answer.",
    })
    void rejectsAnUnusableAnswer(String text, String finishReason, String message) throws Exception {
        try (FakeApi api = new FakeApi(new Response(200, answerBody(text, finishReason)))) {
            assertEquals(message, askAndFail(api).getMessage());
        }
    }

    @ParameterizedTest
    @CsvSource({
        "401, invalid_api_key,      false",
        "402, insufficient_balance, false",
        "429, rate_limited,         true",
        "429, key_limit_reached,    false",
        "503, server_is_overloaded, true",
        "504, deadline_exceeded,    false",
    })
    void neverRepeatsAFailedRequest(int status, String code, boolean retryable) throws Exception {
        String body = """
                {"error": {"message": "Explanation", "type": "%1$s", "code": "%1$s"}}""".formatted(code);

        try (FakeApi api = new FakeApi(new Response(status, body))) {
            ApiError error = askAndFail(api).apiError().orElseThrow();

            assertEquals(new ApiError(status, code, "Explanation", "req_test", Optional.empty()), error);
            assertEquals(retryable, error.isRetryable());
            assertEquals(1, api.requests().size());
        }
    }

    @Test
    void reportsTheCostOfAnInterruptedAttempt() throws Exception {
        String body = """
                {"error": {"message": "Too slow", "code": "deadline_exceeded", "usage": {"cost": 0.0004}}}""";

        try (FakeApi api = new FakeApi(new Response(504, body))) {
            assertEquals(
                    "EasyRoute error 504 deadline_exceeded: Too slow (request req_test), charged $0.000400",
                    askAndFail(api).getMessage());
        }
    }

    @Test
    void survivesAnErrorThatIsNotJson() throws Exception {
        try (FakeApi api = new FakeApi(new Response(502, "<h1>Bad Gateway</h1>"))) {
            assertEquals(
                    "EasyRoute error 502 unknown_error: no explanation (request req_test)",
                    askAndFail(api).getMessage());
        }
    }

    @Test
    void doesNotRepeatTheRequestAfterAClientTimeout() throws Exception {
        try (FakeApi api = new FakeApi(new Response(200, "", null, Duration.ofSeconds(5)))) {
            assertTrue(askAndFail(api).getMessage().startsWith("No response from EasyRoute"));
            assertEquals(1, api.requests().size());
        }
    }

    private static EasyRouteException askAndFail(FakeApi api) {
        try (EasyRouteClient client = api.client()) {
            return assertThrows(EasyRouteException.class, () -> client.ask("Hi"));
        }
    }

    private static String answerBody(String text, String finishReason) {
        return """
                {
                  "id": "chatcmpl-1",
                  "object": "chat.completion",
                  "created": 1798600000,
                  "model": "deepseek-v4.1-flash",
                  "choices": [
                    {
                      "index": 0,
                      "finish_reason": "%s",
                      "message": {"role": "assistant", "content": "%s"}
                    }
                  ],
                  "usage": {"prompt_tokens": 12, "completion_tokens": 5, "total_tokens": 17}
                }
                """.formatted(finishReason, text);
    }
}
