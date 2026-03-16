package com.mm.fund.admin.service;

import com.mm.fund.common.entity.ScheduledTask;

import java.util.List;

public interface TaskManagementService {
    List<ScheduledTask> getAllTasks();
    ScheduledTask getTaskById(Long id);
    ScheduledTask createTask(ScheduledTask task);
    ScheduledTask updateTask(ScheduledTask task);
    void deleteTask(Long id);
    void pauseTask(Long id);
    void resumeTask(Long id);
}
