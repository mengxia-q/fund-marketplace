package com.mm.fund.mcp.config;

import com.mm.fund.util.InternalServiceToken;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpStatus;
import org.springframework.security.config.annotation.web.reactive.EnableWebFluxSecurity;
import org.springframework.security.config.web.server.SecurityWebFiltersOrder;
import org.springframework.security.config.web.server.ServerHttpSecurity;
import org.springframework.security.web.server.SecurityWebFilterChain;
import org.springframework.web.server.WebFilter;

/**
 * The MCP server exposes tools that read any user's holdings, so only the AI agent service may call it.
 * Every request except the health check must carry the internal service token.
 */
@Configuration
@EnableWebFluxSecurity
public class SecurityConfig {

    @Bean
    public SecurityWebFilterChain springSecurityFilterChain(ServerHttpSecurity http,
                                                            @Value("${internal.service-token:}") String token) {
        WebFilter requireInternalToken = (exchange, chain) -> {
            String path = exchange.getRequest().getURI().getPath();
            String provided = exchange.getRequest().getHeaders().getFirst(InternalServiceToken.HEADER);
            if (path.equals("/actuator/health") || InternalServiceToken.matches(token, provided)) {
                return chain.filter(exchange);
            }
            exchange.getResponse().setStatusCode(HttpStatus.UNAUTHORIZED);
            return exchange.getResponse().setComplete();
        };
        return http
                .csrf(ServerHttpSecurity.CsrfSpec::disable)
                .addFilterAt(requireInternalToken, SecurityWebFiltersOrder.AUTHENTICATION)
                .authorizeExchange(exchanges -> exchanges.anyExchange().permitAll())
                .build();
    }
}
