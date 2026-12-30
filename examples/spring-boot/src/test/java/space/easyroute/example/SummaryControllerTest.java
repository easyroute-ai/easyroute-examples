package space.easyroute.example;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.json.JsonContent;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.test.web.servlet.assertj.MvcTestResult;

@SpringBootTest(properties = "EASYROUTE_API_KEY=test-key")
@AutoConfigureMockMvc
@ExtendWith(OutputCaptureExtension.class)
class SummaryControllerTest {

    private static final FakeApi api = new FakeApi();

    @Autowired
    private MockMvcTester mvc;

    @DynamicPropertySource
    static void useFakeApi(DynamicPropertyRegistry registry) {
        registry.add("spring.ai.openai.base-url", api::baseUrl);
    }

    @Test
    void sendsTheDocumentedRequestAndReturnsTheSummary(CapturedOutput output) {
        api.respond(200, answerBody("A short summary.", "stop"));

        assertThat(summarize("A long text with {braces}."))
                .hasStatusOk()
                .bodyJson()
                .isStrictlyEqualTo("""
                        {"summary": "A short summary."}""");

        assertThat(api.requests()).hasSize(1);
        FakeApi.Request request = api.requests().getFirst();
        assertThat(request.method()).isEqualTo("POST");
        assertThat(request.path()).isEqualTo("/v1/chat/completions");
        assertThat(request.headers().getFirst("Authorization")).isEqualTo("Bearer test-key");
        assertThat(request.headers().getFirst("X-EasyRoute-Timeout")).isEqualTo("25000");

        JsonContent body = new JsonContent(request.body());
        assertThat(body).extractingPath("$.model").isEqualTo("deepseek-v4.1-flash");
        assertThat(body).extractingPath("$.max_tokens").isEqualTo(512);
        assertThat(body).extractingPath("$.messages[0].role").isEqualTo("system");
        assertThat(body).extractingPath("$.messages[1].role").isEqualTo("user");
        assertThat(body).extractingPath("$.messages[1].content").isEqualTo("A long text with {braces}.");

        assertThat(output).contains("EasyRoute request req_test: status 200, cost 0.000111 USD");
    }

    @Test
    void rejectsAnEmptyTextWithoutCallingTheApi() {
        api.respond(200, answerBody("Unused.", "stop"));

        assertThat(summarize("")).hasStatus(HttpStatus.BAD_REQUEST);
        assertThat(api.requests()).isEmpty();
    }

    @ParameterizedTest
    @CsvSource({
        "401, invalid_api_key,      502",
        "402, insufficient_balance, 502",
        "429, rate_limited,         503",
        "503, server_is_overloaded, 503",
        "504, deadline_exceeded,    503",
    })
    void neverRepeatsAFailedRequestAndHidesTheReason(int status, String code, int expected, CapturedOutput output) {
        api.respond(status, """
                {"error": {"message": "Explanation", "type": "%1$s", "code": "%1$s"}}""".formatted(code));

        assertThat(summarize("Text")).hasStatus(expected).bodyText().doesNotContain("Explanation", code);

        assertThat(api.requests()).hasSize(1);
        assertThat(output).contains("EasyRoute error " + status + ", request req_test:", code);
    }

    @ParameterizedTest
    @CsvSource({"A short, length", "' ', stop"})
    void rejectsAnUnusableAnswer(String text, String finishReason) {
        api.respond(200, answerBody(text, finishReason));

        assertThat(summarize("Text")).hasStatus(HttpStatus.BAD_GATEWAY);
    }

    private MvcTestResult summarize(String text) {
        return mvc.post()
                .uri("/api/summaries")
                .contentType(MediaType.APPLICATION_JSON)
                .content("""
                        {"text": "%s"}""".formatted(text))
                .exchange();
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
