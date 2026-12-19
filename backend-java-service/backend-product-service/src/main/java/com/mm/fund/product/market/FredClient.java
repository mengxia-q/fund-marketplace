package com.mm.fund.product.market;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.math.BigDecimal;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

/** Reads daily observations from the FRED API (Federal Reserve Bank of St. Louis). */
@Component
public class FredClient {

    public record Observation(LocalDate date, BigDecimal value) {
    }

    private final HttpClient http;
    private final ObjectMapper mapper;
    private final String baseUrl;
    private final String apiKey;

    @Autowired
    public FredClient(ObjectMapper mapper,
                      @Value("${market-index.fred.base-url:https://api.stlouisfed.org/fred}") String baseUrl,
                      @Value("${market-index.fred.api-key:}") String apiKey) {
        this(HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build(), mapper, baseUrl, apiKey);
    }

    FredClient(HttpClient http, ObjectMapper mapper, String baseUrl, String apiKey) {
        this.http = http;
        this.mapper = mapper;
        this.baseUrl = baseUrl;
        this.apiKey = apiKey;
    }

    public boolean isConfigured() {
        return apiKey != null && !apiKey.isBlank();
    }

    /** Observations of one series from the given date on, oldest first. Days without a value are skipped. */
    public List<Observation> observations(String seriesId, LocalDate from) throws IOException, InterruptedException {
        String url = baseUrl + "/series/observations?file_type=json"
                + "&series_id=" + URLEncoder.encode(seriesId, StandardCharsets.UTF_8)
                + "&observation_start=" + from
                + "&api_key=" + URLEncoder.encode(apiKey, StandardCharsets.UTF_8);
        HttpRequest request = HttpRequest.newBuilder(URI.create(url)).timeout(Duration.ofSeconds(30)).GET().build();
        HttpResponse<String> response = http.send(request, HttpResponse.BodyHandlers.ofString());
        if (response.statusCode() != 200) {
            // The URL carries the API key: never log or rethrow it.
            throw new IOException("FRED returned HTTP " + response.statusCode() + " for series " + seriesId);
        }
        return parse(response.body());
    }

    List<Observation> parse(String body) throws IOException {
        List<Observation> result = new ArrayList<>();
        for (JsonNode o : mapper.readTree(body).path("observations")) {
            String value = o.path("value").asText("");
            // FRED marks a day without a value (for example a market holiday) with ".".
            if (value.isBlank() || value.equals(".")) {
                continue;
            }
            result.add(new Observation(LocalDate.parse(o.path("date").asText()), new BigDecimal(value)));
        }
        return result;
    }
}
