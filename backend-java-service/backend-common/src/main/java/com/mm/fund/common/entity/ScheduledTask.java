package com.mm.fund.common.entity;

import jakarta.validation.constraints.NotBlank;
import lombok.Data;

import java.time.LocalDateTime;

@Data
public class ScheduledTask {
    private Long id;

    @NotBlank(message = "Job name cannot be blank")
    private String jobName;

    @NotBlank(message = "Job group cannot be blank")
    private String jobGroup;

    @NotBlank(message = "Cron expression cannot be blank")
    private String cronExpression;

    @NotBlank(message = "Kafka topic cannot be blank")
    private String kafkaTopic;

    private String kafkaMessage;

    private String status;

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}
