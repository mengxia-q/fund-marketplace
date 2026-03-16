package com.mm.fund.task.controller;

import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.task.service.TaskSchedulingService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/tasks")
public class TaskController {

    @Autowired
    private TaskSchedulingService taskSchedulingService;

    @PostMapping("/schedule")
    public ResponseEntity<String> scheduleJob(@RequestBody ScheduleJobRequest request) {
        taskSchedulingService.scheduleJob(request);
        return ResponseEntity.ok("Job scheduled successfully");
    }

    @PostMapping("/pause/{group}/{name}")
    public ResponseEntity<String> pauseJob(@PathVariable String group, @PathVariable String name) {
        taskSchedulingService.pauseJob(name, group);
        return ResponseEntity.ok("Job paused successfully");
    }

    @PostMapping("/resume/{group}/{name}")
    public ResponseEntity<String> resumeJob(@PathVariable String group, @PathVariable String name) {
        taskSchedulingService.resumeJob(name, group);
        return ResponseEntity.ok("Job resumed successfully");
    }

    @DeleteMapping("/{group}/{name}")
    public ResponseEntity<String> deleteJob(@PathVariable String group, @PathVariable String name) {
        taskSchedulingService.deleteJob(name, group);
        return ResponseEntity.ok("Job deleted successfully");
    }
}
