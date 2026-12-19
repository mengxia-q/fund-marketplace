package com.mm.fund.product.market;

import com.fasterxml.jackson.annotation.JsonInclude;

import java.math.BigDecimal;
import java.time.LocalDate;

/**
 * The latest close of an index and its changes, computed here so that the assistant and the web
 * client quote figures instead of calculating them. {@code summary} is the sentence to quote.
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record IndexSummary(
        String indexCode,
        String name,
        boolean available,
        BigDecimal latestClose,
        LocalDate latestDate,
        BigDecimal previousClose,
        LocalDate previousDate,
        BigDecimal changeFromPreviousPct,
        BigDecimal oneMonthChangePct,
        LocalDate oneMonthBaseDate,
        BigDecimal yearToDateChangePct,
        LocalDate yearToDateBaseDate,
        boolean stale,
        String summary,
        String note,
        String source) {

    public static IndexSummary unavailable(String code, String name, String message) {
        return new IndexSummary(code, name, false, null, null, null, null, null, null, null, null, null,
                false, message, null, null);
    }
}
