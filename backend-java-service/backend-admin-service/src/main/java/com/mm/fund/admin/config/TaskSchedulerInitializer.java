package com.mm.fund.admin.config;

import com.mm.fund.admin.client.TaskServiceFeignClient;
import com.mm.fund.admin.mapper.ScheduledTaskMapper;
import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.common.entity.ScheduledTask;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

@Component
public class TaskSchedulerInitializer implements CommandLineRunner {

    private static final Logger logger = LoggerFactory.getLogger(TaskSchedulerInitializer.class);

    @Autowired
    private ScheduledTaskMapper scheduledTaskMapper;

    @Autowired
    private TaskServiceFeignClient taskServiceFeignClient;

    /** The task service may not be registered in Eureka yet when this service starts. */
    static final int MAX_ATTEMPTS = 10;
    static final long RETRY_DELAY_MS = 15_000;

    @Override
    public void run(String... args) {
        List<ScheduledTask> activeTasks = scheduledTaskMapper.findAll().stream()
                .filter(t -> "ACTIVE".equalsIgnoreCase(t.getStatus()))
                .toList();
        if (activeTasks.isEmpty()) {
            logger.info("No active tasks found in database to schedule.");
            return;
        }
        // Retry in the background so a slow task service never blocks or fails this service's startup.
        Thread t = new Thread(() -> scheduleWithRetry(activeTasks, RETRY_DELAY_MS), "task-scheduler-init");
        t.setDaemon(true);
        t.start();
    }

    /** Schedules every task, retrying the ones that failed. Returns the tasks still not scheduled. */
    List<ScheduledTask> scheduleWithRetry(List<ScheduledTask> tasks, long delayMs) {
        List<ScheduledTask> pending = new ArrayList<>(tasks);
        for (int attempt = 1; attempt <= MAX_ATTEMPTS && !pending.isEmpty(); attempt++) {
            if (attempt > 1) {
                try {
                    Thread.sleep(delayMs);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    break;
                }
            }
            List<ScheduledTask> failed = new ArrayList<>();
            for (ScheduledTask task : pending) {
                try {
                    taskServiceFeignClient.scheduleJob(toRequest(task));
                    logger.info("Scheduled job {}/{} with cron {}", task.getJobGroup(), task.getJobName(),
                            task.getCronExpression());
                } catch (Exception e) {
                    failed.add(task);
                    logger.warn("Scheduling job {}/{} failed (attempt {}/{}): {}", task.getJobGroup(),
                            task.getJobName(), attempt, MAX_ATTEMPTS, e.getMessage());
                }
            }
            pending = failed;
        }
        if (pending.isEmpty()) {
            logger.info("All {} active tasks scheduled.", tasks.size());
        } else {
            logger.error("{} tasks could not be scheduled: {}", pending.size(),
                    pending.stream().map(ScheduledTask::getJobName).toList());
        }
        return pending;
    }

    private static ScheduleJobRequest toRequest(ScheduledTask task) {
        ScheduleJobRequest request = new ScheduleJobRequest();
        request.setJobName(task.getJobName());
        request.setJobGroup(task.getJobGroup());
        request.setCronExpression(task.getCronExpression());
        request.setKafkaTopic(task.getKafkaTopic());
        request.setKafkaMessage(task.getKafkaMessage());
        return request;
    }
}
