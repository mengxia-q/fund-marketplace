package com.mm.fund.asset.batch;

import org.springframework.batch.core.explore.JobExplorer;
import org.springframework.batch.integration.partition.StepExecutionRequestHandler;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.integration.annotation.ServiceActivator;

@Configuration
public class PartitionStepExecutionRequestHandler {

    @Autowired
    private JobExplorer jobExplorer;

    @Bean
    @ServiceActivator(inputChannel = "partitionRequestsIn", outputChannel = "partitionRepliesOut")
    public StepExecutionRequestHandler stepExecutionRequestHandler() {
        StepExecutionRequestHandler handler = new StepExecutionRequestHandler();
        handler.setJobExplorer(jobExplorer);
        return handler;
    }
}