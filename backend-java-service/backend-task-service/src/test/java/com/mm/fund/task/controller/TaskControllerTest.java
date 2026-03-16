package com.mm.fund.task.controller;

import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.task.service.TaskSchedulingService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.ResponseEntity;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.doNothing;
import static org.mockito.Mockito.verify;

@ExtendWith(MockitoExtension.class)
class TaskControllerTest {

    @Mock
    private TaskSchedulingService taskSchedulingService;

    @InjectMocks
    private TaskController taskController;

    @Test
    void testScheduleJob() {
        ScheduleJobRequest request = new ScheduleJobRequest();
        request.setJobName("testJob");
        request.setJobGroup("testGroup");
        doNothing().when(taskSchedulingService).scheduleJob(request);

        ResponseEntity<String> response = taskController.scheduleJob(request);
        assertEquals(200, response.getStatusCodeValue());
        assertEquals("Job scheduled successfully", response.getBody());
        verify(taskSchedulingService).scheduleJob(request);
    }

    @Test
    void testPauseJob() {
        doNothing().when(taskSchedulingService).pauseJob("testJob", "testGroup");

        ResponseEntity<String> response = taskController.pauseJob("testGroup", "testJob");
        assertEquals(200, response.getStatusCodeValue());
        assertEquals("Job paused successfully", response.getBody());
        verify(taskSchedulingService).pauseJob("testJob", "testGroup");
    }

    @Test
    void testResumeJob() {
        doNothing().when(taskSchedulingService).resumeJob("testJob", "testGroup");

        ResponseEntity<String> response = taskController.resumeJob("testGroup", "testJob");
        assertEquals(200, response.getStatusCodeValue());
        assertEquals("Job resumed successfully", response.getBody());
        verify(taskSchedulingService).resumeJob("testJob", "testGroup");
    }

    @Test
    void testDeleteJob() {
        doNothing().when(taskSchedulingService).deleteJob("testJob", "testGroup");

        ResponseEntity<String> response = taskController.deleteJob("testGroup", "testJob");
        assertEquals(200, response.getStatusCodeValue());
        assertEquals("Job deleted successfully", response.getBody());
        verify(taskSchedulingService).deleteJob("testJob", "testGroup");
    }
}
