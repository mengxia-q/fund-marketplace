package com.mm.fund.gateway.filter;

import com.mm.fund.util.InternalServiceToken;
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

/**
 * Identity headers are set only by the gateway, from a verified access token.
 * Any identity or internal-token header sent by the client is removed first, so a caller
 * cannot claim to be another user by adding X-User-Id to the request.
 */
@Component
public class AuthGlobalFilter implements GlobalFilter, Ordered {

    static final String USER_ID = "X-User-Id";
    static final String USER_NAME = "X-User-Name";

    private final JwtUtil jwtUtil;

    public AuthGlobalFilter(JwtUtil jwtUtil) {
        this.jwtUtil = jwtUtil;
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        String token = resolveToken(exchange);
        Long userId = null;
        String username = null;
        if (token != null) {
            try {
                String subject = jwtUtil.extractUsername(token);
                if (jwtUtil.validateAccessToken(token, subject)) {
                    username = subject;
                    userId = jwtUtil.extractUserId(token);
                }
            } catch (Exception e) {
                // Invalid or expired token: forward without identity headers.
                // Protected routes are already rejected by SecurityConfig.
            }
        }

        final Long verifiedUserId = userId;
        final String verifiedUsername = username;
        ServerHttpRequest request = exchange.getRequest().mutate().headers(h -> {
            h.remove(USER_ID);
            h.remove(USER_NAME);
            h.remove(InternalServiceToken.HEADER);
            if (verifiedUserId != null) {
                h.set(USER_ID, String.valueOf(verifiedUserId));
            }
            if (verifiedUsername != null) {
                h.set(USER_NAME, verifiedUsername);
            }
        }).build();
        return chain.filter(exchange.mutate().request(request).build());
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
