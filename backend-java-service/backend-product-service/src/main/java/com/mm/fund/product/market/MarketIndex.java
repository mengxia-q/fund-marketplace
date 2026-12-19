package com.mm.fund.product.market;

import java.util.Arrays;
import java.util.Locale;
import java.util.Optional;

/**
 * The indices the platform shows as market context. The code is the FRED series id.
 * Only indices with an official, free daily source are listed; anything else is reported as
 * "no data" rather than estimated.
 */
public enum MarketIndex {

    SP500("S&P 500", "S&P Dow Jones Indices LLC", "SPX", "SANDP500", "SP"),
    NASDAQ100("Nasdaq-100", "Nasdaq, Inc.", "NDX", "NASDAQ100INDEX");

    private final String displayName;
    private final String publisher;
    private final String[] aliases;

    MarketIndex(String displayName, String publisher, String... aliases) {
        this.displayName = displayName;
        this.publisher = publisher;
        this.aliases = aliases;
    }

    public String code() {
        return name();
    }

    public String displayName() {
        return displayName;
    }

    public String publisher() {
        return publisher;
    }

    /** Accepts the series id, the display name or a common ticker, ignoring case, spaces and punctuation. */
    public static Optional<MarketIndex> fromCode(String text) {
        if (text == null) {
            return Optional.empty();
        }
        String key = text.toUpperCase(Locale.ROOT).replaceAll("[^A-Z0-9]", "");
        return Arrays.stream(values())
                .filter(i -> i.name().equals(key)
                        || i.displayName.toUpperCase(Locale.ROOT).replaceAll("[^A-Z0-9]", "").equals(key)
                        || Arrays.asList(i.aliases).contains(key))
                .findFirst();
    }

    public static String supportedList() {
        return String.join(", ", Arrays.stream(values()).map(i -> i.name() + " (" + i.displayName + ")").toList());
    }
}
