package com.mm.fund.product.market;

import com.mm.fund.common.entity.MarketIndexValue;
import com.mm.fund.product.repository.MarketIndexValueRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.io.IOException;
import java.math.BigDecimal;
import java.time.Clock;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class MarketIndexServiceTest {

    @Mock
    private MarketIndexValueRepository repository;
    @Mock
    private FredClient fred;

    private MarketIndexService service;

    private static final LocalDate TODAY = LocalDate.of(2026, 12, 18);

    @BeforeEach
    void setUp() {
        Clock clock = Clock.fixed(TODAY.atStartOfDay(ZoneId.of("America/New_York")).toInstant(),
                ZoneId.of("America/New_York"));
        service = new MarketIndexService(repository, fred, clock);
    }

    private static MarketIndexValue row(String date, String close) {
        MarketIndexValue v = new MarketIndexValue();
        v.setIndexCode("SP500");
        v.setValueDate(LocalDate.parse(date));
        v.setCloseValue(new BigDecimal(close));
        return v;
    }

    private void history(MarketIndexValue... rows) {
        when(repository.findFirstByIndexCodeOrderByValueDateDesc("SP500")).thenReturn(Optional.of(rows[rows.length - 1]));
        when(repository.findByIndexCodeAndValueDateGreaterThanEqualOrderByValueDateAsc(eq("SP500"), any()))
                .thenReturn(List.of(rows));
    }

    @Test
    void summaryComputesDayMonthAndYearToDateChanges() {
        history(row("2025-12-31", "5000.00"), row("2026-11-16", "5800.00"), row("2026-11-17", "5900.00"),
                row("2026-12-16", "6000.00"), row("2026-12-17", "6030.00"));

        IndexSummary s = service.summary("SP500").orElseThrow();

        assertTrue(s.available());
        assertEquals(new BigDecimal("6030.00"), s.latestClose());
        assertEquals(new BigDecimal("0.50"), s.changeFromPreviousPct());
        // One month before 2026-12-17 is 2026-11-17: that close is the base.
        assertEquals(LocalDate.parse("2026-11-17"), s.oneMonthBaseDate());
        assertEquals(new BigDecimal("2.20"), s.oneMonthChangePct());
        assertEquals(LocalDate.parse("2025-12-31"), s.yearToDateBaseDate());
        assertEquals(new BigDecimal("20.60"), s.yearToDateChangePct());
        assertFalse(s.stale());
        assertEquals("The S&P 500 closed at 6,030.00 on 2026-12-17 (data as of 2026-12-17): +0.50% from the "
                + "previous close on 2026-12-16, +2.20% over one month (since 2026-11-17), +20.60% year to date "
                + "(since 2025-12-31).", s.summary());
        assertTrue(s.note().contains("not a real-time quote"));
        assertTrue(s.source().contains("FRED"));
    }

    @Test
    void negativeChangesHaveNoPlusSign() {
        history(row("2026-12-16", "6000.00"), row("2026-12-17", "5970.00"));
        IndexSummary s = service.summary("SP500").orElseThrow();
        assertEquals(new BigDecimal("-0.50"), s.changeFromPreviousPct());
        assertTrue(s.summary().contains("-0.50% from the previous close"));
        assertNull(s.oneMonthChangePct());   // no close a month back: left out, not guessed
        assertFalse(s.summary().contains("one month"));
    }

    @Test
    void oldDataIsMarkedStale() {
        history(row("2026-12-01", "6000.00"), row("2026-12-02", "6010.00"));
        IndexSummary s = service.summary("SP500").orElseThrow();
        assertTrue(s.stale());
        assertTrue(s.summary().contains("newer data has not been loaded"));
    }

    @Test
    void indexWithoutDataIsUnavailable() {
        when(repository.findFirstByIndexCodeOrderByValueDateDesc("NASDAQ100")).thenReturn(Optional.empty());
        IndexSummary s = service.summary("Nasdaq 100").orElseThrow();
        assertFalse(s.available());
        assertNull(s.latestClose());
    }

    @Test
    void unsupportedIndexIsEmpty() {
        assertTrue(service.summary("RUSSELL2000").isEmpty());
        assertTrue(service.summary("Dow Jones").isEmpty());
    }

    @Test
    void refreshDoesNothingWithoutApiKey() throws Exception {
        when(fred.isConfigured()).thenReturn(false);
        assertEquals(0, service.refresh());
        verify(fred, never()).observations(anyString(), any());
    }

    @Test
    void refreshStoresOnlyNewClosesAfterTheLastStoredDay() throws Exception {
        when(fred.isConfigured()).thenReturn(true);
        when(repository.findFirstByIndexCodeOrderByValueDateDesc("SP500")).thenReturn(Optional.of(row("2026-12-15", "1")));
        when(repository.findFirstByIndexCodeOrderByValueDateDesc("NASDAQ100")).thenReturn(Optional.empty());
        when(fred.observations("SP500", LocalDate.parse("2026-12-16"))).thenReturn(List.of(
                new FredClient.Observation(LocalDate.parse("2026-12-16"), new BigDecimal("6000.00")),
                new FredClient.Observation(LocalDate.parse("2026-12-17"), new BigDecimal("6030.00"))));
        when(repository.existsByIndexCodeAndValueDate("SP500", LocalDate.parse("2026-12-16"))).thenReturn(true);
        when(repository.existsByIndexCodeAndValueDate("SP500", LocalDate.parse("2026-12-17"))).thenReturn(false);
        // First load of an empty series goes back HISTORY_DAYS; a failure there must not undo the other.
        when(fred.observations("NASDAQ100", TODAY.minusDays(MarketIndexService.HISTORY_DAYS)))
                .thenThrow(new IOException("FRED returned HTTP 500"));

        assertEquals(1, service.refresh());

        ArgumentCaptor<MarketIndexValue> saved = ArgumentCaptor.forClass(MarketIndexValue.class);
        verify(repository, times(1)).save(saved.capture());
        assertEquals(LocalDate.parse("2026-12-17"), saved.getValue().getValueDate());
        assertEquals(new BigDecimal("6030.00"), saved.getValue().getCloseValue());
    }
}
