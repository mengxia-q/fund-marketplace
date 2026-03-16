package com.mm.fund.asset.config;

import com.mm.fund.asset.batch.*;
import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.common.entity.UserAsset;
import org.springframework.batch.core.Job;
import org.springframework.batch.core.Step;
import org.springframework.batch.core.job.builder.JobBuilder;
import org.springframework.batch.core.partition.PartitionHandler;
import org.springframework.batch.core.repository.JobRepository;
import org.springframework.batch.core.step.builder.StepBuilder;
import org.springframework.batch.core.configuration.annotation.StepScope;
import org.springframework.batch.integration.partition.MessageChannelPartitionHandler;
import org.springframework.batch.item.ItemReader;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.client.discovery.DiscoveryClient;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.integration.core.MessagingTemplate;
import org.springframework.messaging.MessageChannel;
import org.springframework.messaging.PollableChannel;
import org.springframework.transaction.PlatformTransactionManager;

import java.util.List;

/**
 * Configuration for high-performance batch processing with multi-threading
 * This configuration provides a job that uses batching and multi-threading for optimal performance
 */
@Configuration
public class HighPerformanceBatchConfig {

    @Autowired
    private MultiThreadedUserAssetPnlProcessor multiThreadedUserAssetPnlProcessor;

    @Autowired
    private BatchedUserAssetWriter batchedUserAssetWriter;

    @Autowired
    public UserAssetMapper userAssetMapper;

    @Autowired
    public UserAssetPartitioner userAssetPartitioner;

    @Autowired
    private MessagingTemplate messagingTemplate;

    @Autowired
    private DiscoveryClient discoveryClient;

    // == High Performance Slave Step Definition ==
    @Bean
    @StepScope
    public ItemReader<List<UserAsset>> highPerformanceUserAssetPartitionReader(
            @Value("#{stepExecutionContext['minId']}") long minId,
            @Value("#{stepExecutionContext['maxId']}") long maxId) {
        // Use batch size of 100 to create batches of 100 assets each for multi-threaded processing
        return new BatchedUserAssetReader(userAssetMapper, minId, maxId, 100);
    }

    @Bean
    public Step highPerformanceSlaveStep(JobRepository jobRepository, PlatformTransactionManager transactionManager) {
        return new StepBuilder("highPerformanceSlaveStep", jobRepository)
                .<List<UserAsset>, List<UserAsset>>chunk(10, transactionManager) // Process 10 batches of assets per chunk
                .reader(highPerformanceUserAssetPartitionReader(0, 0))
                .processor(multiThreadedUserAssetPnlProcessor)
                .writer(batchedUserAssetWriter)
                .build();
    }

    // == High Performance Master Step Definition ==
    @Bean
    public PartitionHandler highPerformancePartitionHandler(
            @Qualifier("partitionRepliesIn") PollableChannel partitionRepliesIn,
            @Qualifier("partitionRequestsOut") MessageChannel partitionRequestsOut) {
        MessageChannelPartitionHandler partitionHandler = new MessageChannelPartitionHandler();
        partitionHandler.setStepName("highPerformanceSlaveStep");
        int gridSize = discoveryClient.getInstances("backend-asset-service").size();
        partitionHandler.setGridSize(Math.max(1, gridSize)); // Ensure gridSize is at least 1
        partitionHandler.setMessagingOperations(messagingTemplate);
        partitionHandler.setReplyChannel(partitionRepliesIn);
        messagingTemplate.setDefaultChannel(partitionRequestsOut);
        return partitionHandler;
    }

    @Bean
    public Step highPerformanceMasterStep(JobRepository jobRepository, Step highPerformanceSlaveStep, PartitionHandler highPerformancePartitionHandler) {
        return new StepBuilder("highPerformanceMasterStep", jobRepository)
                .partitioner(highPerformanceSlaveStep.getName(), userAssetPartitioner)
                .partitionHandler(highPerformancePartitionHandler)
                .build();
    }

    // == High Performance Job Definition ==
    @Bean
    public Job updateUserAssetsHighPerformanceJob(JobRepository jobRepository, @Qualifier("highPerformanceMasterStep") Step step) {
        return new JobBuilder("updateUserAssetsHighPerformanceJob", jobRepository)
                .start(step)
                .build();
    }
}