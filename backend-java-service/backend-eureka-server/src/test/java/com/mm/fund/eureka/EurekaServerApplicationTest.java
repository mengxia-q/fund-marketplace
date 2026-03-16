package com.mm.fund.eureka;

import org.junit.jupiter.api.Test;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.annotation.DirtiesContext;

// Use minimal configuration to avoid complex dependency issues
@SpringBootTest(classes = EurekaServerApplicationTest.MinimalConfig.class, properties = {
        "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration," +
                "org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration," +
                "org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration," +
                "org.springframework.boot.autoconfigure.web.ServerPropertiesAutoConfiguration," +
                "org.springframework.boot.autoconfigure.jmx.JmxAutoConfiguration"
})
@DirtiesContext
class EurekaServerApplicationTest {

    @Test
    void contextLoads() {
        // Tests that the application context loads successfully
    }

    @SpringBootApplication(scanBasePackages = "com.mm.fund.eureka") // Only scan specific packages to avoid loading
                                                                    // components from other services
    static class MinimalConfig {
        // Minimal configuration class
    }
}