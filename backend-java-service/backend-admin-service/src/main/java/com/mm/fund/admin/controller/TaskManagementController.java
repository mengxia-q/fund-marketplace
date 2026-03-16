package com.mm.fund.admin.controller;

import com.mm.fund.admin.service.TaskManagementService;
import com.mm.fund.common.entity.ScheduledTask;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/admin/tasks")
@Validated
public class TaskManagementController {

    @Autowired
    private TaskManagementService taskManagementService;

    @GetMapping
    @PreAuthorize("hasAuthority('task:view')")
    public List<ScheduledTask> getAllTasks() {
        return taskManagementService.getAllTasks();
    }

    @GetMapping("/{id}")
    @PreAuthorize("hasAuthority('task:view')")
    public ScheduledTask getTaskById(@PathVariable Long id) {
        return taskManagementService.getTaskById(id);
    }

    @PostMapping
    @PreAuthorize("hasAuthority('task:edit')")
    public ScheduledTask createTask(@Valid @RequestBody ScheduledTask task) {
        return taskManagementService.createTask(task);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasAuthority('task:edit')")
    public ScheduledTask updateTask(@PathVariable Long id, @Valid @RequestBody ScheduledTask task) {
        task.setId(id);
        return taskManagementService.updateTask(task);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasAuthority('task:edit')")
    public ResponseEntity<Void> deleteTask(@PathVariable Long id) {
        taskManagementService.deleteTask(id);
        return ResponseEntity.noContent().build();
    }

    @PostMapping("/{id}/pause")
    @PreAuthorize("hasAuthority('task:edit')")
    public ResponseEntity<Void> pauseTask(@PathVariable Long id) {
        taskManagementService.pauseTask(id);
        return ResponseEntity.ok().build();
    }

    @PostMapping("/{id}/resume")
    @PreAuthorize("hasAuthority('task:edit')")
    public ResponseEntity<Void> resumeTask(@PathVariable Long id) {
        taskManagementService.resumeTask(id);
        return ResponseEntity.ok().build();
    }
}
