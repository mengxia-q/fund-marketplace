package com.mm.fund.asset.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.task.TaskExecutor;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;

/**
 * Configuration for thread pools used in batch processing
 */
@Configuration
public class BatchThreadConfig {

    /**
     * Task executor for multi-threaded batch processing
     * 
     * Key considerations for thread pool sizing:
     * - Core pool size: minimum number of threads
     * - Max pool size: maximum number of threads
     * - Queue capacity: maximum number of tasks that can be queued
     * - Thread names: for better debugging and monitoring
     */
    @Bean(name = "batchTaskExecutor")
    public TaskExecutor batchTaskExecutor() {
        ThreadPoolTaskExecutor executor = new ThreadPoolTaskExecutor();
        
        // Core pool size: minimum number of threads always available
        executor.setCorePoolSize(4);
        
        // Max pool size: maximum number of threads that can be created
        executor.setMaxPoolSize(10);
        
        // Queue capacity: maximum number of tasks to queue before rejecting
        executor.setQueueCapacity(100);
        
        // Thread name prefix for better identification
        executor.setThreadNamePrefix("batch-worker-");
        
        // Allow core threads to timeout when idle
        executor.setAllowCoreThreadTimeOut(true);
        
        // Keep alive time for threads beyond core size
        executor.setKeepAliveSeconds(60);
        
        executor.initialize();
        return executor;
    }
}