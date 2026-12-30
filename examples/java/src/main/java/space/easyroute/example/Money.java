package space.easyroute.example;

import java.math.BigDecimal;
import java.util.Locale;

final class Money {

    private Money() {}

    static String format(BigDecimal usd) {
        return String.format(Locale.ROOT, "$%.6f", usd);
    }
}
