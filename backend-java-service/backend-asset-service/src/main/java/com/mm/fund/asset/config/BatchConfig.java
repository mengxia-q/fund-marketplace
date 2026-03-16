package com.mm.fund.asset.config;

import org.springframework.batch.core.configuration.annotation.EnableBatchProcessing;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.integration.config.EnableIntegration;

@Configuration
@EnableBatchProcessing
@EnableIntegration
@Import(HighPerformanceBatchConfig.class)
public class BatchConfig {
}
