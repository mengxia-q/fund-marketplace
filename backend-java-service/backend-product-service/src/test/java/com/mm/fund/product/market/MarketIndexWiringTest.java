package com.mm.fund.product.market;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mm.fund.product.repository.MarketIndexValueRepository;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;

/** The market beans must be creatable by Spring itself (unit tests call the constructors directly). */
class MarketIndexWiringTest {

    @Test
    void springCanCreateTheMarketBeans() {
        new ApplicationContextRunner()
                .withBean(ObjectMapper.class)
                .withBean(MarketIndexValueRepository.class, () -> mock(MarketIndexValueRepository.class))
                .withBean(FredClient.class)
                .withBean(MarketIndexService.class)
                .withBean(MarketIndexController.class)
                .run(ctx -> {
                    assertThat(ctx).hasNotFailed();
                    assertThat(ctx.getBean(FredClient.class).isConfigured()).isFalse();
                });
    }
}
