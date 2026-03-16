package com.mm.fund.admin.service.impl;

import com.mm.fund.admin.client.TaskServiceFeignClient;
import com.mm.fund.admin.mapper.ScheduledTaskMapper;
import com.mm.fund.admin.service.TaskManagementService;
import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.common.entity.ScheduledTask;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@Transactional
public class TaskManagementServiceImpl implements TaskManagementService {

    private static final Logger logger = LoggerFactory.getLogger(TaskManagementServiceImpl.class);

    @Autowired
    private ScheduledTaskMapper scheduledTaskMapper;

    @Autowired
    private TaskServiceFeignClient taskServiceFeignClient;

    @Override
    public List<ScheduledTask> getAllTasks() {
        logger.info("Retrieving all scheduled tasks from database");
        List<ScheduledTask> tasks = scheduledTaskMapper.findAll();
        logger.info("Retrieved {} scheduled tasks", tasks.size());
        return tasks;
    }

    @Override
    public ScheduledTask getTaskById(Long id) {
        logger.info("Retrieving scheduled task with ID: {}", id);
        ScheduledTask task = scheduledTaskMapper.findById(id);
        if (task == null) {
            logger.warn("Scheduled task with ID {} not found", id);
            throw new RuntimeException("Task not found with ID: " + id);
        }
        logger.info("Retrieved scheduled task: {}", task.getJobName());
        return task;
    }

    @Override
    public ScheduledTask createTask(ScheduledTask task) {
        logger.info("Creating new scheduled task: name={}, group={}", task.getJobName(), task.getJobGroup());
        task.setStatus("ACTIVE");
        scheduledTaskMapper.insert(task);
        logger.info("Saved scheduled task to database with ID: {}", task.getId());

        // Delegate scheduling execution to task service
        ScheduleJobRequest request = new ScheduleJobRequest();
        request.setJobName(task.getJobName());
        request.setJobGroup(task.getJobGroup());
        request.setCronExpression(task.getCronExpression());
        request.setKafkaTopic(task.getKafkaTopic());
        request.setKafkaMessage(task.getKafkaMessage());

        taskServiceFeignClient.scheduleJob(request);
        logger.info("Requested task service to schedule job: {}/{}", 
            task.getJobGroup(), task.getJobName());

        return task;
    }

    @Override
    public ScheduledTask updateTask(ScheduledTask task) {
        logger.info("Updating scheduled task with ID: {}", task.getId());
        ScheduledTask existingTask = scheduledTaskMapper.findById(task.getId());
        if (existingTask == null) {
            logger.error("Scheduled task with ID {} not found for update", task.getId());
            throw new RuntimeException("Task not found with ID: " + task.getId());
        }

        // First, delete the old job from the scheduler if it already exists
        taskServiceFeignClient.deleteJob(existingTask.getJobGroup(), existingTask.getJobName());
        logger.info("Requested task service to delete existing job: {}/{}", 
            existingTask.getJobGroup(), existingTask.getJobName());
        logger.info("Requested task service to delete existing job before update: {}/{}", 
            existingTask.getJobGroup(), existingTask.getJobName());

        // Update the database with new values
        scheduledTaskMapper.update(task);
        logger.info("Updated scheduled task in database: {}", task.getJobName());

        // Then, schedule the new job if it is active
        if ("ACTIVE".equals(task.getStatus())) {
            ScheduleJobRequest request = new ScheduleJobRequest();
            request.setJobName(task.getJobName());
            request.setJobGroup(task.getJobGroup());
            request.setCronExpression(task.getCronExpression());
            request.setKafkaTopic(task.getKafkaTopic());
            request.setKafkaMessage(task.getKafkaMessage());
            taskServiceFeignClient.scheduleJob(request);
            logger.info("Requested task service to schedule updated job: {}/{}", 
                task.getJobGroup(), task.getJobName());
        } else {
            logger.info("Task {} is marked as inactive, skipping scheduling", task.getJobName());
        }

        return task;
    }

    @Override
    public void deleteTask(Long id) {
        logger.info("Deleting scheduled task with ID: {}", id);
        ScheduledTask task = scheduledTaskMapper.findById(id);
        if (task != null) {
            taskServiceFeignClient.deleteJob(task.getJobGroup(), task.getJobName());
            logger.info("Requested task service to delete job: {}/{}", 
                task.getJobGroup(), task.getJobName());
            scheduledTaskMapper.delete(id);
            logger.info("Deleted scheduled task from database with ID: {}", id);
        } else {
            logger.warn("Attempted to delete non-existent task with ID: {}", id);
            throw new RuntimeException("Task not found with ID: " + id);
        }
    }

    @Override
    public void pauseTask(Long id) {
        logger.info("Pausing scheduled task with ID: {}", id);
        ScheduledTask task = scheduledTaskMapper.findById(id);
        if (task != null) {
            if ("ACTIVE".equals(task.getStatus())) {
                task.setStatus("PAUSED");
                scheduledTaskMapper.update(task);
                logger.info("Updated task status to PAUSED in database: {}", task.getJobName());
                
                taskServiceFeignClient.pauseJob(task.getJobGroup(), task.getJobName());
                logger.info("Requested task service to pause job: {}/{}", 
                    task.getJobGroup(), task.getJobName());
            } else {
                logger.warn("Cannot pause task {} with status {}, it must be ACTIVE", 
                    task.getJobName(), task.getStatus());
                throw new RuntimeException("Task " + task.getJobName() + " is not ACTIVE, cannot pause");
            }
        } else {
            logger.error("Task with ID {} not found for pause operation", id);
            throw new RuntimeException("Task not found with ID: " + id);
        }
    }

    @Override
    public void resumeTask(Long id) {
        logger.info("Resuming scheduled task with ID: {}", id);
        ScheduledTask task = scheduledTaskMapper.findById(id);
        if (task != null) {
            if ("PAUSED".equals(task.getStatus())) {
                task.setStatus("ACTIVE");
                scheduledTaskMapper.update(task);
                logger.info("Updated task status to ACTIVE in database: {}", task.getJobName());
                
                taskServiceFeignClient.resumeJob(task.getJobGroup(), task.getJobName());
                logger.info("Requested task service to resume job: {}/{}", 
                    task.getJobGroup(), task.getJobName());
            } else {
                logger.warn("Cannot resume task {} with status {}, it must be PAUSED", 
                    task.getJobName(), task.getStatus());
                throw new RuntimeException("Task " + task.getJobName() + " is not PAUSED, cannot resume");
            }
        } else {
            logger.error("Task with ID {} not found for resume operation", id);
            throw new RuntimeException("Task not found with ID: " + id);
        }
    }
}
