package com.mm.fund.product.market;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class MarketIndexTest {

    @ParameterizedTest
    @ValueSource(strings = {"SP500", "sp500", "S&P 500", "s&p500", "SPX"})
    void sp500Names(String name) {
        assertEquals(MarketIndex.SP500, MarketIndex.fromCode(name).orElseThrow());
    }

    @ParameterizedTest
    @ValueSource(strings = {"NASDAQ100", "Nasdaq-100", "nasdaq 100", "NDX"})
    void nasdaq100Names(String name) {
        assertEquals(MarketIndex.NASDAQ100, MarketIndex.fromCode(name).orElseThrow());
    }

    /** The Nasdaq Composite and indices without a free official source are not the same thing: no match. */
    @ParameterizedTest
    @ValueSource(strings = {"NASDAQ", "Russell 2000", "RUT", "DJIA", ""})
    void otherIndicesAreNotMatched(String name) {
        assertTrue(MarketIndex.fromCode(name).isEmpty());
    }
}
