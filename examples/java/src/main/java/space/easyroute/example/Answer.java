package space.easyroute.example;

import java.math.BigDecimal;
import java.util.Optional;

/**
 * A complete reply of the model.
 *
 * @param costUsd empty if the API did not report it, which does not mean "free"
 */
public record Answer(
        String text, String model, long inputTokens, long outputTokens, Optional<BigDecimal> costUsd) {}
