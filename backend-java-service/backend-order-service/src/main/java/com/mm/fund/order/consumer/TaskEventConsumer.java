package com.mm.fund.order.consumer;

import com.mm.fund.common.constant.ErrorConstant;
import com.mm.fund.order.service.FundOrderService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

@Component
public class TaskEventConsumer {

    private static final Logger logger = LoggerFactory.getLogger(TaskEventConsumer.class);

    @Autowired
    private FundOrderService fundOrderService;

    @KafkaListener(topics = "TASK_TRIGGER_SALES_STATS", groupId = "fund-order-group")
    public void handleSalesStatsTask(String message) {
        logger.info("Received message from Kafka topic TASK_TRIGGER_SALES_STATS: {}", message);
        logger.info("Received task trigger for calculating sales stats. Message: {}", message);
        try {
            fundOrderService.calculateDailySalesStats();
            logger.info("Successfully finished calculating sales stats.");
        } catch (Exception e) {
            logger.error("{}, handleSalesStatsTask fail, param=>{},error=>", ErrorConstant.JOB_ERROR, message, e);
        }
    }
}
