package com.mm.fund.product.market;

import com.mm.fund.common.entity.MarketIndexValue;
import com.mm.fund.product.repository.MarketIndexValueRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.text.DecimalFormat;
import java.text.DecimalFormatSymbols;
import java.time.Clock;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;

/**
 * Daily closes of US market indices from FRED, kept in MySQL and shown as market context.
 * The platform's funds are simulated, so index data is never used to value or compare them.
 */
@Service
public class MarketIndexService {

    private static final Logger logger = LoggerFactory.getLogger(MarketIndexService.class);

    /** Market dates are US Eastern. */
    public static final ZoneId MARKET_ZONE = ZoneId.of("America/New_York");
    static final int HISTORY_DAYS = 400;
    /** A close older than this many days is reported as stale (covers weekends and holidays). */
    static final int STALE_AFTER_DAYS = 5;

    static final String NOTE = "Daily closing level, not a real-time quote. Market context only: the platform's "
            + "funds are simulated and are not managed against this index, so do not compare their performance "
            + "with it, and do not use it to predict anything.";

    private final MarketIndexValueRepository repository;
    private final FredClient fred;
    private final Clock clock;

    @Autowired
    public MarketIndexService(MarketIndexValueRepository repository, FredClient fred) {
        this(repository, fred, Clock.system(MARKET_ZONE));
    }

    MarketIndexService(MarketIndexValueRepository repository, FredClient fred, Clock clock) {
        this.repository = repository;
        this.fred = fred;
        this.clock = clock;
    }

    /** Loads closes newer than the last stored one. Returns the number of new rows. */
    public int refresh() {
        if (!fred.isConfigured()) {
            logger.warn("FRED_API_KEY is not set: market index data is not refreshed.");
            return 0;
        }
        int added = 0;
        for (MarketIndex index : MarketIndex.values()) {
            try {
                LocalDate from = repository.findFirstByIndexCodeOrderByValueDateDesc(index.code())
                        .map(v -> v.getValueDate().plusDays(1))
                        .orElse(today().minusDays(HISTORY_DAYS));
                int n = 0;
                for (FredClient.Observation o : fred.observations(index.code(), from)) {
                    if (!repository.existsByIndexCodeAndValueDate(index.code(), o.date())) {
                        MarketIndexValue v = new MarketIndexValue();
                        v.setIndexCode(index.code());
                        v.setValueDate(o.date());
                        v.setCloseValue(o.value());
                        repository.save(v);
                        n++;
                    }
                }
                logger.info("Market index {}: {} new closes from {}", index.code(), n, from);
                added += n;
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return added;
            } catch (Exception e) {
                // One failing series must not stop the others; the stored data stays as it is.
                logger.error("Market index {} refresh failed: {}", index.code(), e.getMessage());
            }
        }
        return added;
    }

    public List<IndexSummary> summaries() {
        List<IndexSummary> list = new ArrayList<>();
        for (MarketIndex index : MarketIndex.values()) {
            list.add(summary(index));
        }
        return list;
    }

    /** Empty if the platform has no source for this index at all. */
    public Optional<IndexSummary> summary(String code) {
        return MarketIndex.fromCode(code).map(this::summary);
    }

    IndexSummary summary(MarketIndex index) {
        Optional<MarketIndexValue> latestRow = repository.findFirstByIndexCodeOrderByValueDateDesc(index.code());
        if (latestRow.isEmpty()) {
            return IndexSummary.unavailable(index.code(), index.displayName(),
                    "No data has been loaded for the " + index.displayName() + " yet.");
        }
        LocalDate latestDate = latestRow.get().getValueDate();
        List<MarketIndexValue> rows = repository.findByIndexCodeAndValueDateGreaterThanEqualOrderByValueDateAsc(
                index.code(), latestDate.minusDays(HISTORY_DAYS));
        MarketIndexValue latest = rows.get(rows.size() - 1);
        MarketIndexValue previous = rows.size() > 1 ? rows.get(rows.size() - 2) : null;
        MarketIndexValue monthBase = lastOnOrBefore(rows, latestDate.minusMonths(1));
        MarketIndexValue yearBase = lastOnOrBefore(rows, LocalDate.of(latestDate.getYear() - 1, 12, 31));
        boolean stale = latestDate.isBefore(today().minusDays(STALE_AFTER_DAYS));

        BigDecimal close = latest.getCloseValue();
        BigDecimal dayPct = previous == null ? null : pct(previous.getCloseValue(), close);
        BigDecimal monthPct = monthBase == null ? null : pct(monthBase.getCloseValue(), close);
        BigDecimal ytdPct = yearBase == null ? null : pct(yearBase.getCloseValue(), close);

        StringBuilder s = new StringBuilder()
                .append("The ").append(index.displayName()).append(" closed at ").append(number(close))
                .append(" on ").append(latestDate).append(" (data as of ").append(latestDate).append(")");
        List<String> changes = new ArrayList<>();
        if (dayPct != null) {
            changes.add(signed(dayPct) + " from the previous close on " + previous.getValueDate());
        }
        if (monthPct != null) {
            changes.add(signed(monthPct) + " over one month (since " + monthBase.getValueDate() + ")");
        }
        if (ytdPct != null) {
            changes.add(signed(ytdPct) + " year to date (since " + yearBase.getValueDate() + ")");
        }
        if (!changes.isEmpty()) {
            s.append(": ").append(String.join(", ", changes));
        }
        s.append(".");
        if (stale) {
            s.append(" This is the latest close the platform has; newer data has not been loaded.");
        }

        return new IndexSummary(index.code(), index.displayName(), true, close, latestDate,
                previous == null ? null : previous.getCloseValue(), previous == null ? null : previous.getValueDate(),
                dayPct, monthPct, monthBase == null ? null : monthBase.getValueDate(),
                ytdPct, yearBase == null ? null : yearBase.getValueDate(), stale, s.toString(), NOTE,
                "FRED, Federal Reserve Bank of St. Louis, series " + index.code() + " (" + index.publisher() + ")");
    }

    private LocalDate today() {
        return LocalDate.now(clock);
    }

    private static MarketIndexValue lastOnOrBefore(List<MarketIndexValue> rows, LocalDate date) {
        MarketIndexValue found = null;
        for (MarketIndexValue r : rows) {
            if (r.getValueDate().isAfter(date)) {
                break;
            }
            found = r;
        }
        return found;
    }

    static BigDecimal pct(BigDecimal from, BigDecimal to) {
        return to.subtract(from).multiply(BigDecimal.valueOf(100)).divide(from, 2, RoundingMode.HALF_UP);
    }

    static String signed(BigDecimal pct) {
        return (pct.signum() > 0 ? "+" : "") + pct.toPlainString() + "%";
    }

    static String number(BigDecimal value) {
        DecimalFormat f = new DecimalFormat("#,##0.00", DecimalFormatSymbols.getInstance(Locale.US));
        return f.format(value);
    }
}
