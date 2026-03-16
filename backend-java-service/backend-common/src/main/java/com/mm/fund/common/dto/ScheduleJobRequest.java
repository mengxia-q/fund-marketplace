package com.mm.fund.common.dto;

import lombok.Data;

@Data
public class ScheduleJobRequest {
    private String jobName;
    private String jobGroup;
    private String cronExpression;
    private String kafkaTopic;
    private String kafkaMessage;
}
