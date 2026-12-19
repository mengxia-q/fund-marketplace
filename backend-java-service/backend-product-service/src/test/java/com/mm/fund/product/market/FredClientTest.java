package com.mm.fund.product.market;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.math.BigDecimal;
import java.net.http.HttpClient;
import java.net.http.HttpResponse;
import java.time.LocalDate;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class FredClientTest {

    @Test
    void parseSkipsDaysWithoutAValue() throws IOException {
        FredClient client = new FredClient(new ObjectMapper(), "https://example.test", "key");
        List<FredClient.Observation> obs = client.parse("""
                {"observations": [
                  {"date": "2026-12-24", "value": "6100.25"},
                  {"date": "2026-12-25", "value": "."},
                  {"date": "2026-12-26", "value": "6110.5"}
                ]}""");
        assertEquals(2, obs.size());
        assertEquals(LocalDate.parse("2026-12-24"), obs.get(0).date());
        assertEquals(new BigDecimal("6110.5"), obs.get(1).value());
    }

    @Test
    void notConfiguredWithoutKey() {
        assertFalse(new FredClient(new ObjectMapper(), "https://example.test", "").isConfigured());
        assertFalse(new FredClient(new ObjectMapper(), "https://example.test", null).isConfigured());
    }

    @Test
    @SuppressWarnings("unchecked")
    void errorMessageNeverContainsTheApiKey() throws Exception {
        HttpClient http = mock(HttpClient.class);
        HttpResponse<String> response = mock(HttpResponse.class);
        when(response.statusCode()).thenReturn(400);
        when(http.send(any(), any(HttpResponse.BodyHandler.class))).thenReturn((HttpResponse) response);
        FredClient client = new FredClient(http, new ObjectMapper(), "https://example.test", "secret-key-123");

        IOException e = assertThrows(IOException.class, () -> client.observations("SP500", LocalDate.parse("2026-01-01")));
        assertFalse(e.getMessage().contains("secret-key-123"));
        assertTrue(e.getMessage().contains("SP500"));
    }
}
