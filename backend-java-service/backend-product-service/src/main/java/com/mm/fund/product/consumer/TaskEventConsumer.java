package com.mm.fund.product.consumer;

import com.mm.fund.common.constant.ErrorConstant;
import com.mm.fund.product.service.FundProductService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

@Component
public class TaskEventConsumer {

    private static final Logger logger = LoggerFactory.getLogger(TaskEventConsumer.class);

    @Autowired
    private FundProductService fundProductService;

    @KafkaListener(topics = "TASK_TRIGGER_UPDATE_NET_VALUE", groupId = "fund-product-group")
    public void handleUpdateNetValueTask(String message) {
        logger.info("Received message from Kafka topic TASK_TRIGGER_UPDATE_NET_VALUE: {}", message);
        // We can pass parameters in the message in the future, for now, just trigger the job.
        logger.info("Received task trigger for updating net values. Message: {}", message);
        try {
            fundProductService.updateNetValues();
            logger.info("Successfully finished updating net values.");
        } catch (Exception e) {
            logger.error("{}, handleUpdateNetValueTask fail, param=>{},error=>", ErrorConstant.JOB_ERROR, message, e);
        }
    }
}
