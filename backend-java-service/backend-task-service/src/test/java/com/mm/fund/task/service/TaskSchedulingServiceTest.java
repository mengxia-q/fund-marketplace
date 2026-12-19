package com.mm.fund.task.service;

import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.task.service.impl.TaskSchedulingServiceImpl;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.quartz.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anySet;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class TaskSchedulingServiceTest {

    @Mock
    private Scheduler scheduler;

    @InjectMocks
    private TaskSchedulingServiceImpl taskSchedulingService;

    private ScheduleJobRequest jobRequest;

    @BeforeEach
    void setUp() {
        jobRequest = new ScheduleJobRequest();
        jobRequest.setJobName("testJob");
        jobRequest.setJobGroup("testGroup");
        jobRequest.setCronExpression("0 0 1 * * ?");
        jobRequest.setKafkaTopic("TEST_TOPIC");
        jobRequest.setKafkaMessage("test message");
    }

    @Test
    void scheduleJobReplacesAnExistingJobOfTheSameName() throws Exception {
        taskSchedulingService.scheduleJob(jobRequest);

        // replace = true: scheduling the same job again (admin service restart) must not fail
        verify(scheduler).scheduleJob(any(JobDetail.class), anySet(), eq(true));
    }

    @Test
    void testPauseJob() throws Exception {
        // When
        taskSchedulingService.pauseJob("testJob", "testGroup");

        // Then
        verify(scheduler).pauseJob(any(JobKey.class));
    }

    @Test
    void testResumeJob() throws Exception {
        // When
        taskSchedulingService.resumeJob("testJob", "testGroup");

        // Then
        verify(scheduler).resumeJob(any(JobKey.class));
    }

    @Test
    void testDeleteJob() throws Exception {
        // When
        taskSchedulingService.deleteJob("testJob", "testGroup");

        // Then
        verify(scheduler).deleteJob(any(JobKey.class));
    }
}