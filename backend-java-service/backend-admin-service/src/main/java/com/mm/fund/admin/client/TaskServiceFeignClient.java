package com.mm.fund.admin.client;

import com.mm.fund.common.dto.ScheduleJobRequest;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;

@FeignClient(name = "backend-task-service", path = "/api/tasks")
public interface TaskServiceFeignClient {

    @PostMapping("/schedule")
    ResponseEntity<String> scheduleJob(@RequestBody ScheduleJobRequest request);

    @PostMapping("/pause/{group}/{name}")
    ResponseEntity<String> pauseJob(@PathVariable("group") String jobGroup, @PathVariable("name") String jobName);

    @PostMapping("/resume/{group}/{name}")
    ResponseEntity<String> resumeJob(@PathVariable("group") String jobGroup, @PathVariable("name") String jobName);

    @DeleteMapping("/{group}/{name}")
    ResponseEntity<String> deleteJob(@PathVariable("group") String jobGroup, @PathVariable("name") String jobName);
}
