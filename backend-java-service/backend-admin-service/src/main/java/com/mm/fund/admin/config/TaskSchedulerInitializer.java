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

import java.util.List;

@Component
public class TaskSchedulerInitializer implements CommandLineRunner {

    private static final Logger logger = LoggerFactory.getLogger(TaskSchedulerInitializer.class);

    @Autowired
    private ScheduledTaskMapper scheduledTaskMapper;

    @Autowired
    private TaskServiceFeignClient taskServiceFeignClient;

    @Override
    public void run(String... args) throws Exception {
        logger.info("Initializing and scheduling tasks from database...");
        
        List<ScheduledTask> tasks = scheduledTaskMapper.findAll();
        List<ScheduledTask> activeTasks = tasks.stream()
                .filter(t -> "ACTIVE".equals(t.getStatus()) || "ACTIVE".equalsIgnoreCase(t.getStatus()))
                .toList();

        if (activeTasks.isEmpty()) {
            logger.info("No active tasks found in database to schedule.");
            return;
        }

        for (ScheduledTask task : activeTasks) {
            try {
                // Check if job already exists in scheduler, and if so, delete it first for clean state
                logger.info("Scheduling task from database: {}/{} with cron: {}", 
                    task.getJobGroup(), task.getJobName(), task.getCronExpression());
                
                ScheduleJobRequest request = new ScheduleJobRequest();
                request.setJobName(task.getJobName());
                request.setJobGroup(task.getJobGroup());
                request.setCronExpression(task.getCronExpression());
                request.setKafkaTopic(task.getKafkaTopic());
                request.setKafkaMessage(task.getKafkaMessage());

                taskServiceFeignClient.scheduleJob(request);
                logger.info("Successfully scheduled job {}/{} from database on startup", 
                    task.getJobGroup(), task.getJobName());

            } catch (Exception e) {
                logger.error("Failed to schedule job {}/{} on startup", task.getJobGroup(), task.getJobName(), e);
            }
        }
        logger.info("Task scheduling initialization complete. Total tasks: {} Active tasks: {}", 
            tasks.size(), activeTasks.size());
    }
}
