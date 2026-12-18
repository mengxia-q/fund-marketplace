package com.mm.fund.mcp.config;

import com.mm.fund.util.InternalServiceToken;
import feign.RequestInterceptor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.http.HttpMessageConverters;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;

@Configuration
public class FeignConfig {

    @Bean
    public HttpMessageConverters messageConverters() {
        return new HttpMessageConverters(new MappingJackson2HttpMessageConverter());
    }

    /** Authenticates this service to internal endpoints of other services. */
    @Bean
    public RequestInterceptor internalServiceTokenInterceptor(@Value("${internal.service-token:}") String token) {
        return template -> template.header(InternalServiceToken.HEADER, token);
    }
}
