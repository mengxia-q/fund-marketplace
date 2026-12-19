package com.mm.fund.mcp.tools;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mm.fund.mcp.client.AssetClient;
import com.mm.fund.mcp.client.ProductClient;
import feign.FeignException;
import feign.Request;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class FundToolsIndexTest {

    private final ProductClient product = mock(ProductClient.class);
    private final FundTools tools = new FundTools(mock(AssetClient.class), product, new ObjectMapper());

    @Test
    void returnsTheSummaryAsJson() {
        when(product.getIndexSummary("SP500")).thenReturn(Map.of("indexCode", "SP500",
                "summary", "The S&P 500 closed at 6,030.00 on 2026-12-17 (data as of 2026-12-17)."));
        String out = tools.getIndexLevel("SP500");
        assertTrue(out.contains("data as of 2026-12-17"));
    }

    @Test
    void unsupportedIndexPassesOnWhichIndicesExist() {
        String body = "{\"indexCode\":\"RUSSELL2000\",\"available\":false,\"summary\":\"The platform has no data "
                + "for 'RUSSELL2000'. Available indices: SP500 (S&P 500), NASDAQ100 (Nasdaq-100).\"}";
        Request request = Request.create(Request.HttpMethod.GET, "/public/market/indices/RUSSELL2000", Map.of(),
                null, StandardCharsets.UTF_8, null);
        when(product.getIndexSummary("RUSSELL2000")).thenThrow(new FeignException.NotFound("Not Found", request,
                body.getBytes(StandardCharsets.UTF_8), Map.of()));
        String out = tools.getIndexLevel("RUSSELL2000");
        assertTrue(out.contains("\"available\":false"));
        assertTrue(out.contains("Available indices"));
    }
}
