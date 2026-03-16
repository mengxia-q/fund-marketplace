package com.mm.fund.gateway.filter;

import com.mm.fund.util.JwtUtil;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.http.HttpHeaders;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

@Component
public class AuthGlobalFilter implements GlobalFilter, Ordered {

    private final JwtUtil jwtUtil;

    public AuthGlobalFilter(JwtUtil jwtUtil) {
        this.jwtUtil = jwtUtil;
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        String path = exchange.getRequest().getURI().getPath();

        // Only apply to AI Agent routes
        if (path.startsWith("/api/v1/chat")) {
            String token = resolveToken(exchange);
            if (token != null) {
                try {
                    String username = jwtUtil.extractUsername(token);
                    if (jwtUtil.validateAccessToken(token, username)) {
                        Long userId = jwtUtil.extractUserId(token);
                        ServerHttpRequest request = exchange.getRequest().mutate()
                                .header("X-User-Id", userId != null ? String.valueOf(userId) : "")
                                .header("X-User-Name", username)
                                .build();
                        return chain.filter(exchange.mutate().request(request).build());
                    }
                } catch (Exception e) {
                    // Token invalid or expired, let the downstream service handle it or block it
                    // here
                    // For now, we just proceed, but without the header, the downstream might reject
                    // it
                }
            }
        }
        return chain.filter(exchange);
    }

    private String resolveToken(ServerWebExchange exchange) {
        String bearerToken = exchange.getRequest().getHeaders().getFirst(HttpHeaders.AUTHORIZATION);
        if (StringUtils.hasText(bearerToken) && bearerToken.startsWith("Bearer ")) {
            return bearerToken.substring(7);
        }
        return null;
    }

    @Override
    public int getOrder() {
        return 0; // Run before NettyRoutingFilter
    }
}
