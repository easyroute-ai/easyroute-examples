package space.easyroute.example;

import com.openai.client.OpenAIClient;
import com.openai.client.okhttp.OpenAIOkHttpClient;
import com.openai.core.http.Headers;
import com.openai.core.http.HttpResponseFor;
import com.openai.errors.OpenAIIoException;
import com.openai.errors.OpenAIServiceException;
import com.openai.models.chat.completions.ChatCompletion;
import com.openai.models.chat.completions.ChatCompletion.Choice;
import com.openai.models.chat.completions.ChatCompletion.Choice.FinishReason;
import com.openai.models.chat.completions.ChatCompletionCreateParams;
import com.openai.models.chat.completions.ChatCompletionMessage;
import com.openai.models.completions.CompletionUsage;
import java.math.BigDecimal;
import java.time.Duration;
import java.util.List;
import java.util.Optional;

/** Asks AI models questions through the EasyRoute API with the official OpenAI Java SDK. */
public final class EasyRouteClient implements AutoCloseable {

    private static final String BASE_URL = "https://api.easyroute.space/v1";
    private static final String MODEL = "deepseek-v4.1-flash";
    private static final int MAX_TOKENS = 512;

    /** EasyRoute stops waiting for the model after this time. */
    private static final Duration SERVER_TIMEOUT = Duration.ofSeconds(25);

    /**
     * Longer than the server timeout on purpose: a request abandoned by the client is still completed
     * by the model and charged in full.
     */
    private static final Duration CLIENT_TIMEOUT = Duration.ofSeconds(30);

    private final OpenAIClient openai;

    public EasyRouteClient(String apiKey) {
        this(apiKey, BASE_URL, CLIENT_TIMEOUT);
    }

    EasyRouteClient(String apiKey, String baseUrl, Duration timeout) {
        openai = OpenAIOkHttpClient.builder()
                .apiKey(apiKey)
                .baseUrl(baseUrl)
                .timeout(timeout)
                .maxRetries(0)
                .putHeader("X-EasyRoute-Timeout", Long.toString(SERVER_TIMEOUT.toMillis()))
                .build();
    }

    /**
     * Sends one question. The client never retries on its own, so one call is at most one paid request.
     *
     * @throws EasyRouteException if the question was not answered
     */
    public Answer ask(String question) {
        ChatCompletionCreateParams params = ChatCompletionCreateParams.builder()
                .model(MODEL)
                .maxCompletionTokens(MAX_TOKENS)
                .addUserMessage(question)
                .build();

        try (HttpResponseFor<ChatCompletion> response =
                openai.chat().completions().withRawResponse().create(params)) {
            ChatCompletion completion = response.parse();
            Optional<CompletionUsage> usage = completion.usage();

            return new Answer(
                    completeText(completion),
                    completion.model().orElse(MODEL),
                    usage.flatMap(CompletionUsage::promptTokens).orElse(0L),
                    usage.flatMap(CompletionUsage::completionTokens).orElse(0L),
                    cost(response.headers()));
        } catch (OpenAIServiceException e) {
            throw new EasyRouteException(ApiError.from(e), e);
        } catch (OpenAIIoException e) {
            throw new EasyRouteException("No response from EasyRoute: " + e.getMessage(), e);
        }
    }

    @Override
    public void close() {
        openai.close();
    }

    /** Returns the text of the answer unless it is empty or cut off. */
    private static String completeText(ChatCompletion completion) {
        Choice choice = completion.choices().stream()
                .flatMap(List::stream)
                .findFirst()
                .orElseThrow(() -> new EasyRouteException("The model returned no answer."));

        String finishReason = choice.finishReason().map(FinishReason::toString).orElse("none");
        if (!finishReason.equals("stop")) {
            throw new EasyRouteException("The answer is incomplete, finish reason: " + finishReason + ".");
        }

        return choice.message()
                .flatMap(ChatCompletionMessage::content)
                .map(String::strip)
                .filter(text -> !text.isEmpty())
                .orElseThrow(() -> new EasyRouteException("The model returned an empty answer."));
    }

    /** The typed usage has no "cost", but EasyRoute sends the same amount in a header. */
    private static Optional<BigDecimal> cost(Headers headers) {
        return headers.values("X-EasyRoute-Cost").stream().findFirst().map(BigDecimal::new);
    }
}
