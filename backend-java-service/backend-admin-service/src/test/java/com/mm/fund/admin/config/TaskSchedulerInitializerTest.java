package com.mm.fund.admin.config;

import com.mm.fund.admin.client.TaskServiceFeignClient;
import com.mm.fund.admin.mapper.ScheduledTaskMapper;
import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.common.entity.ScheduledTask;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.ResponseEntity;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class TaskSchedulerInitializerTest {

    @Mock
    private ScheduledTaskMapper mapper;
    @Mock
    private TaskServiceFeignClient taskService;
    @InjectMocks
    private TaskSchedulerInitializer initializer;

    private static ScheduledTask task(String name) {
        ScheduledTask t = new ScheduledTask();
        t.setJobName(name);
        t.setJobGroup("product-tasks");
        t.setCronExpression("0 0 14 ? * TUE-SAT");
        t.setKafkaTopic("TOPIC_" + name);
        t.setStatus("ACTIVE");
        return t;
    }

    @Test
    void retriesTasksThatFailedBecauseTheTaskServiceWasNotReady() {
        List<String> calls = new ArrayList<>();
        when(taskService.scheduleJob(any(ScheduleJobRequest.class))).thenAnswer(inv -> {
            String name = inv.<ScheduleJobRequest>getArgument(0).getJobName();
            calls.add(name);
            // "b" fails the first time, as when the task service is not yet in Eureka
            if (name.equals("b") && calls.stream().filter("b"::equals).count() == 1) {
                throw new RuntimeException("Load balancer does not contain an instance");
            }
            return ResponseEntity.ok("ok");
        });

        List<ScheduledTask> left = initializer.scheduleWithRetry(List.of(task("a"), task("b")), 0);

        assertTrue(left.isEmpty());
        assertEquals(List.of("a", "b", "b"), calls);   // only the failed task is retried
    }

    @Test
    void givesUpAfterTheMaximumNumberOfAttempts() {
        when(taskService.scheduleJob(any(ScheduleJobRequest.class))).thenThrow(new RuntimeException("down"));

        List<ScheduledTask> left = initializer.scheduleWithRetry(List.of(task("a")), 0);

        assertEquals(1, left.size());
        verify(taskService, times(TaskSchedulerInitializer.MAX_ATTEMPTS)).scheduleJob(any(ScheduleJobRequest.class));
    }
}
