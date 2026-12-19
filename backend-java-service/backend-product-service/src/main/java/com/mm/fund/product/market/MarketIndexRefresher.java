package com.mm.fund.product.market;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

/**
 * Refreshes index data when the scheduled task fires (task service -> Kafka), and once at startup
 * so that a fresh install has data without waiting for the schedule.
 */
@Component
public class MarketIndexRefresher {

    public static final String TOPIC = "TASK_TRIGGER_UPDATE_MARKET_INDEX";
    private static final Logger logger = LoggerFactory.getLogger(MarketIndexRefresher.class);

    private final MarketIndexService service;
    private final boolean refreshOnStartup;

    public MarketIndexRefresher(MarketIndexService service,
                                @Value("${market-index.refresh-on-startup:true}") boolean refreshOnStartup) {
        this.service = service;
        this.refreshOnStartup = refreshOnStartup;
    }

    @KafkaListener(topics = TOPIC, groupId = "fund-product-group")
    public void onTask(String message) {
        logger.info("Received {} task: {}", TOPIC, message);
        service.refresh();
    }

    @EventListener(ApplicationReadyEvent.class)
    public void onStartup() {
        if (refreshOnStartup) {
            Thread t = new Thread(service::refresh, "market-index-startup-refresh");
            t.setDaemon(true);
            t.start();
        }
    }
}
