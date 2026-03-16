package com.mm.fund.task.job;

import org.quartz.JobDataMap;
import org.quartz.JobExecutionContext;
import org.quartz.JobExecutionException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.quartz.QuartzJobBean;
import org.springframework.stereotype.Component;

@Component
public class TriggerEventJob extends QuartzJobBean {

    private static final Logger logger = LoggerFactory.getLogger(TriggerEventJob.class);

    public static final String KEY_KAFKA_TOPIC = "kafkaTopic";
    public static final String KEY_KAFKA_MESSAGE = "kafkaMessage";

    @Autowired
    private KafkaTemplate<String, String> kafkaTemplate;

    @Override
    protected void executeInternal(JobExecutionContext context) throws JobExecutionException {
        logger.info("Starting job {}", context.getJobDetail().getKey());
        JobDataMap jobDataMap = context.getJobDetail().getJobDataMap();
        String topic = jobDataMap.getString(KEY_KAFKA_TOPIC);
        String message = jobDataMap.getString(KEY_KAFKA_MESSAGE);

        if (topic == null) {
            logger.error("Kafka topic is missing in JobDataMap for job {}", context.getJobDetail().getKey());
            return;
        }

        logger.info("Triggering job {}. Preparing to send message to Kafka topic: {} with message: {}", context.getJobDetail().getKey(), topic, message);
        kafkaTemplate.send(topic, message);
        logger.info("Message successfully sent to Kafka topic {} by job {}", topic, context.getJobDetail().getKey());
        logger.info("Finished job {}", context.getJobDetail().getKey());
    }
}
