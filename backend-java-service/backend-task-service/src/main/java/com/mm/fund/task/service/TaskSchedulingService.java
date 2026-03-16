package com.mm.fund.task.service;

import com.mm.fund.common.dto.ScheduleJobRequest;

public interface TaskSchedulingService {
    void scheduleJob(ScheduleJobRequest request);
    void pauseJob(String jobName, String jobGroup);
    void resumeJob(String jobName, String jobGroup);
    void deleteJob(String jobName, String jobGroup);
}
