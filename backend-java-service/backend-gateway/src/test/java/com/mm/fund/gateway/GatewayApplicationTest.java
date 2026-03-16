package com.mm.fund.gateway;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.annotation.DirtiesContext;

@SpringBootTest(classes = GatewayApplication.class, webEnvironment = SpringBootTest.WebEnvironment.NONE, // Do not start
                                                                                                         // web server
        properties = {
                "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,"
                        +
                        "org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.security.oauth2.resource.servlet.OAuth2ResourceServerAutoConfiguration,"
                        +
                        "org.springframework.boot.autoconfigure.security.servlet.SecurityAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.security.reactive.ReactiveSecurityAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.security.oauth2.client.servlet.OAuth2ClientAutoConfiguration,"
                        +
                        "org.springframework.boot.autoconfigure.web.ServerPropertiesAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.web.servlet.ConditionalOnWebApplicationTestProcessingAutoConfiguration,"
                        +
                        "org.springframework.boot.autoconfigure.web.servlet.WebMvcAutoConfiguration," +
                        "org.springframework.cloud.gateway.config.GatewayAutoConfiguration," +
                        "org.springframework.cloud.gateway.config.GatewayMetricsAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.http.HttpMessageConvertersAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.jackson.JacksonAutoConfiguration," +
                        "org.springframework.boot.autoconfigure.websocket.servlet.WebSocketServletAutoConfiguration",
                "spring.main.allow-bean-definition-overriding=true"
        })
@DirtiesContext
class GatewayApplicationTest {

    @Test
    void contextLoads() {
        // Tests that the application context loads successfully
    }
}