package com.mm.fund.eureka;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.annotation.Order;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
@EnableWebSecurity
public class EurekaSecurityConfig {

    @Bean
    @Order(1) // Higher precedence to handle Eureka endpoints first
    public SecurityFilterChain eurekaFilterChain(HttpSecurity http) throws Exception {
        http
                .authorizeHttpRequests(authz -> authz
                        .requestMatchers("/eureka/**", "/")
                        .permitAll() // Allow Eureka endpoints and root
                        .anyRequest()
                        .authenticated() // Other requests require auth
                );
        http.csrf(csrf -> csrf.disable());

        return http.build();
    }
}