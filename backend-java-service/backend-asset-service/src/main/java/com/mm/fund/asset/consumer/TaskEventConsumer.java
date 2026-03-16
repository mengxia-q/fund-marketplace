package com.mm.fund.asset.consumer;

import com.mm.fund.common.constant.ErrorConstant;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.core.Job;
import org.springframework.batch.core.JobParameters;
import org.springframework.batch.core.JobParametersBuilder;
import org.springframework.batch.core.launch.JobLauncher;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Lazy;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

@Component
public class TaskEventConsumer {

    private static final Logger logger = LoggerFactory.getLogger(TaskEventConsumer.class);

    @Autowired
    private JobLauncher jobLauncher;

    @Lazy
    @Autowired
    @Qualifier("updateUserAssetsHighPerformanceJob")
    private Job updateUserAssetsHighPerformanceJob;

    @KafkaListener(topics = "TASK_TRIGGER_UPDATE_USER_ASSETS", groupId = "fund-asset-group")
    public void handleUpdateUserAssetsTask(String message) {
        logger.info("Received message from Kafka topic TASK_TRIGGER_UPDATE_USER_ASSETS: {}", message);
        logger.info("Received task trigger for updating user assets. Launching high-performance batch job. Message: {}", message);
        try {
            JobParameters jobParameters = new JobParametersBuilder()
                    .addLong("time", System.currentTimeMillis())
                    .toJobParameters();
            // Use the high-performance job which includes multi-threading
            jobLauncher.run(updateUserAssetsHighPerformanceJob, jobParameters);
            logger.info("Successfully launched high-performance job to update user assets.");
        } catch (Exception e) {
            logger.error("{}, handleUpdateUserAssetsTask fail, param=>{},error=>", ErrorConstant.JOB_ERROR, message, e);
        }
    }
}
