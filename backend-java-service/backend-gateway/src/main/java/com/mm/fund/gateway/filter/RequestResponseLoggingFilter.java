package com.mm.fund.gateway.filter;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.http.HttpHeaders;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import java.util.stream.Collectors;

@Component
public class RequestResponseLoggingFilter implements GlobalFilter, Ordered {

    private static final Logger logger = LoggerFactory.getLogger(RequestResponseLoggingFilter.class);

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        // Log incoming request
        String method = exchange.getRequest().getMethod().name();
        String path = exchange.getRequest().getURI().getPath();
        String query = exchange.getRequest().getURI().getQuery();
        
        // Safely log headers to avoid NPE when headers contain null values
        String headers = safeHeadersToString(exchange.getRequest().getHeaders());

        String logMessage = String.format("Incoming Request: %s %s%s, Headers: %s",
                method, path, query != null ? "?" + query : "", headers);
        logger.info(logMessage);

        // Continue with the request
        return chain.filter(exchange).doFinally(signalType -> {
            // Log response
            int statusCode = exchange.getResponse().getStatusCode() != null ?
                    exchange.getResponse().getStatusCode().value() : 0;
            String responseHeaders = safeHeadersToString(exchange.getResponse().getHeaders());

            String responseLogMessage = String.format("Outgoing Response: %d for %s %s, Headers: %s",
                    statusCode, method, path, responseHeaders);
            logger.info(responseLogMessage);
        });
    }

    /**
     * Safely convert HttpHeaders to string to avoid NPE when header names are null
     */
    private String safeHeadersToString(HttpHeaders headers) {
        try {
            return headers.entrySet().stream()
                    .filter(entry -> entry.getValue() != null)
                    .map(entry -> {
                        try {
                            if (entry.getKey() == null) {
                                return "null=" + entry.getValue();
                            }
                            return entry.getKey() + "=" + entry.getValue();
                        } catch (Exception e) {
                            logger.warn("Error converting header with key '{}': {}", entry.getKey(), e.getMessage());
                            return (entry.getKey() != null ? entry.getKey() : "null") + "={Error converting value}";
                        }
                    })
                    .collect(Collectors.joining(", ", "{", "}"));
        } catch (Exception e) {
            logger.warn("Error converting headers to string: " + e.getMessage());
            return "{Header conversion error}";
        }
    }

    @Override
    public int getOrder() {
        return -1; // Run before other filters
    }
}