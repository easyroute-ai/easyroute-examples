package space.easyroute.example;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.openai.errors.OpenAIServiceException;
import java.math.BigDecimal;
import java.util.Optional;
import java.util.Set;

/**
 * An error response of EasyRoute.
 *
 * @param code stable: "insufficient_balance", "deadline_exceeded" and so on
 * @param message for people, in the language of the account
 * @param requestId finds the request in the EasyRoute log
 * @param costUsd charged for interrupted attempts, empty if unknown or nothing
 */
public record ApiError(int status, String code, String message, String requestId, Optional<BigDecimal> costUsd) {

    /** "deadline_exceeded" is not here on purpose: every interrupted attempt is paid. */
    private static final Set<String> RETRYABLE = Set.of("rate_limited", "too_many_concurrent", "server_is_overloaded");

    /** Whether it makes sense to repeat the request after a pause. */
    public boolean isRetryable() {
        return RETRYABLE.contains(code);
    }

    static ApiError from(OpenAIServiceException e) {
        Optional<Details> details = Details.from(e);

        return new ApiError(
                e.statusCode(),
                details.map(Details::code).orElse("unknown_error"),
                details.map(Details::message).orElse("no explanation"),
                e.requestId().orElse("unknown"),
                details.map(Details::usage).map(Usage::cost));
    }

    String describe() {
        String text = "EasyRoute error %d %s: %s (request %s)".formatted(status, code, message, requestId);

        return costUsd.map(usd -> text + ", charged " + Money.format(usd)).orElse(text);
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    private record Details(String code, String message, Usage usage) {

        static Optional<Details> from(OpenAIServiceException e) {
            try {
                return Optional.ofNullable(e.body().convert(Details.class));
            } catch (RuntimeException notJson) {
                return Optional.empty();
            }
        }
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    private record Usage(BigDecimal cost) {}
}
