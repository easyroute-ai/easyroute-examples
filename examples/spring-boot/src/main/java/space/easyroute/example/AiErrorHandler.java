package space.easyroute.example;

import com.openai.errors.OpenAIException;
import com.openai.errors.OpenAIServiceException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** Logs the reason of a failure and hides it from the visitor. */
@RestControllerAdvice
class AiErrorHandler {

    private static final Logger log = LoggerFactory.getLogger(AiErrorHandler.class);

    @ExceptionHandler
    ProblemDetail handle(OpenAIServiceException e) {
        // The body has a stable "code" and, for a 504, the "usage" with the cost of interrupted attempts.
        log.error("EasyRoute error {}, request {}: {}", e.statusCode(), requestId(e), e.body());

        return switch (e.statusCode()) {
            case 429, 503, 504 ->
                ProblemDetail.forStatusAndDetail(
                        HttpStatus.SERVICE_UNAVAILABLE, "The AI service is busy, try again later.");
            default -> unavailable();
        };
    }

    @ExceptionHandler({OpenAIException.class, UnusableAnswerException.class})
    ProblemDetail handle(RuntimeException e) {
        log.error("EasyRoute did not answer the question", e);

        return unavailable();
    }

    private static String requestId(OpenAIServiceException e) {
        return e.headers().values("X-Request-Id").stream().findFirst().orElse("unknown");
    }

    private static ProblemDetail unavailable() {
        return ProblemDetail.forStatusAndDetail(HttpStatus.BAD_GATEWAY, "The AI service is unavailable.");
    }
}
