package com.mm.fund.task.service.impl;

import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.task.job.TriggerEventJob;
import com.mm.fund.task.service.TaskSchedulingService;
import org.quartz.*;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service
public class TaskSchedulingServiceImpl implements TaskSchedulingService {

    private static final Logger logger = LoggerFactory.getLogger(TaskSchedulingServiceImpl.class);

    @Autowired
    private Scheduler scheduler;

    @Override
    public void scheduleJob(ScheduleJobRequest request) {
        try {
            JobDetail jobDetail = JobBuilder.newJob(TriggerEventJob.class)
                    .withIdentity(request.getJobName(), request.getJobGroup())
                    .usingJobData(TriggerEventJob.KEY_KAFKA_TOPIC, request.getKafkaTopic())
                    .usingJobData(TriggerEventJob.KEY_KAFKA_MESSAGE, request.getKafkaMessage())
                    .build();

            CronTrigger trigger = TriggerBuilder.newTrigger()
                    .withIdentity(request.getJobName() + "-trigger", request.getJobGroup())
                    .withSchedule(CronScheduleBuilder.cronSchedule(request.getCronExpression()))
                    .build();

            // Replace an existing job of the same name (for example when the admin service restarts and
            // schedules the tasks from the database again) instead of failing.
            scheduler.scheduleJob(jobDetail, java.util.Set.of(trigger), true);
            logger.info("Scheduled job {} in group {} with cron expression {}", 
                request.getJobName(), request.getJobGroup(), request.getCronExpression());
        } catch (SchedulerException e) {
            logger.error("Error scheduling job {} in group {}", request.getJobName(), request.getJobGroup(), e);
            throw new RuntimeException(e);
        }
    }

    @Override
    public void pauseJob(String jobName, String jobGroup) {
        try {
            scheduler.pauseJob(new JobKey(jobName, jobGroup));
            logger.info("Paused job {} in group {}", jobName, jobGroup);
        } catch (SchedulerException e) {
            logger.error("Error pausing job {} in group {}", jobName, jobGroup, e);
            throw new RuntimeException(e);
        }
    }

    @Override
    public void resumeJob(String jobName, String jobGroup) {
        try {
            scheduler.resumeJob(new JobKey(jobName, jobGroup));
            logger.info("Resumed job {} in group {}", jobName, jobGroup);
        } catch (SchedulerException e) {
            logger.error("Error resuming job {} in group {}", jobName, jobGroup, e);
            throw new RuntimeException(e);
        }
    }

    @Override
    public void deleteJob(String jobName, String jobGroup) {
        try {
            scheduler.deleteJob(new JobKey(jobName, jobGroup));
            logger.info("Deleted job {} in group {}", jobName, jobGroup);
        } catch (SchedulerException e) {
            logger.error("Error deleting job {} in group {}", jobName, jobGroup, e);
            throw new RuntimeException(e);
        }
    }
}
