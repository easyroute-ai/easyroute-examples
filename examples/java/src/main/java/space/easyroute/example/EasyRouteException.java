package space.easyroute.example;

import java.util.Optional;

/** The question was not answered: EasyRoute reported an error, did not respond, or the answer is unusable. */
public final class EasyRouteException extends RuntimeException {

    private final ApiError apiError;

    EasyRouteException(String message) {
        this(message, null);
    }

    EasyRouteException(String message, Throwable cause) {
        super(message, cause);
        apiError = null;
    }

    EasyRouteException(ApiError apiError, Throwable cause) {
        super(apiError.describe(), cause);
        this.apiError = apiError;
    }

    /** The error response of EasyRoute, or empty if there was none. */
    public Optional<ApiError> apiError() {
        return Optional.ofNullable(apiError);
    }
}
