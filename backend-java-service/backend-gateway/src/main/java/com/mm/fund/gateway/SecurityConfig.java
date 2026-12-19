package com.mm.fund.gateway;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.reactive.EnableWebFluxSecurity;
import org.springframework.security.config.web.server.SecurityWebFiltersOrder;
import org.springframework.security.config.web.server.ServerHttpSecurity;
import org.springframework.security.web.server.SecurityWebFilterChain;
import org.springframework.web.cors.reactive.CorsConfigurationSource;

@Configuration
@EnableWebFluxSecurity
public class SecurityConfig {

        private final JwtAuthenticationWebFilter jwtAuthenticationWebFilter;
        private final CorsConfigurationSource corsConfigurationSource;

        public SecurityConfig(JwtAuthenticationWebFilter jwtAuthenticationWebFilter,
                        CorsConfigurationSource corsConfigurationSource) {
                this.jwtAuthenticationWebFilter = jwtAuthenticationWebFilter;
                this.corsConfigurationSource = corsConfigurationSource;
        }

        @Bean
        public SecurityWebFilterChain springSecurityFilterChain(ServerHttpSecurity http) {
                http
                                .cors(cors -> cors.configurationSource(corsConfigurationSource))
                                .authorizeExchange(exchange -> exchange
                                                // Service-to-service endpoints are never reachable from outside,
                                                // including through the discovery-locator routes (/<service>/internal/**)
                                                .pathMatchers("/internal/**", "/*/internal/**").denyAll()
                                                // Public endpoints, no authentication required (use /** to match all
                                                // sub-paths)
                                                .pathMatchers(
                                                                "/admin/user/login",
                                                                "/admin/user/register",
                                                                "/admin/user/refresh",
                                                                "/public/**", // Allow all public endpoints
                                                                "/actuator/health",
                                                                "/actuator/info",
                                                                "/swagger-ui/**",
                                                                "/v3/api-docs/**",
                                                                // /api/v1/** (AI assistant) now requires a valid token
                                                                "/api/support/**",
                                                                "/ws/support/**") // Allow WebSocket connections (auth
                                                                                  // handled by service)
                                                .permitAll()
                                                // All other requests require authentication
                                                .anyExchange().authenticated())
                                .addFilterAt(jwtAuthenticationWebFilter, SecurityWebFiltersOrder.AUTHENTICATION)
                                // Disable CSRF for stateless API gateway
                                .csrf(csrf -> csrf.disable());

                return http.build();
        }
}