package com.mm.fund.admin.controller;

import com.mm.fund.admin.service.TaskManagementService;
import com.mm.fund.common.entity.ScheduledTask;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.ResponseEntity;

import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doNothing;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class TaskManagementControllerTest {

    @Mock
    private TaskManagementService taskManagementService;

    @InjectMocks
    private TaskManagementController taskManagementController;

    private ScheduledTask task;

    @BeforeEach
    void setUp() {
        task = new ScheduledTask();
        task.setId(1L);
        task.setJobName("Test Task");
    }

    @Test
    void testGetAllTasks() {
        when(taskManagementService.getAllTasks()).thenReturn(Arrays.asList(task));

        List<ScheduledTask> result = taskManagementController.getAllTasks();
        assertEquals(1, result.size());
        verify(taskManagementService).getAllTasks();
    }

    @Test
    void testGetTaskById() {
        when(taskManagementService.getTaskById(1L)).thenReturn(task);

        ScheduledTask result = taskManagementController.getTaskById(1L);
        assertNotNull(result);
        assertEquals("Test Task", result.getJobName());
        verify(taskManagementService).getTaskById(1L);
    }

    @Test
    void testCreateTask() {
        when(taskManagementService.createTask(any(ScheduledTask.class))).thenReturn(task);

        ScheduledTask result = taskManagementController.createTask(task);
        assertNotNull(result);
        verify(taskManagementService).createTask(task);
    }

    @Test
    void testUpdateTask() {
        when(taskManagementService.updateTask(any(ScheduledTask.class))).thenReturn(task);

        ScheduledTask result = taskManagementController.updateTask(1L, task);
        assertNotNull(result);
        assertEquals(1L, task.getId());
        verify(taskManagementService).updateTask(task);
    }

    @Test
    void testDeleteTask() {
        doNothing().when(taskManagementService).deleteTask(1L);

        ResponseEntity<Void> response = taskManagementController.deleteTask(1L);
        assertEquals(204, response.getStatusCodeValue());
        verify(taskManagementService).deleteTask(1L);
    }

    @Test
    void testPauseTask() {
        doNothing().when(taskManagementService).pauseTask(1L);

        ResponseEntity<Void> response = taskManagementController.pauseTask(1L);
        assertEquals(200, response.getStatusCodeValue());
        verify(taskManagementService).pauseTask(1L);
    }

    @Test
    void testResumeTask() {
        doNothing().when(taskManagementService).resumeTask(1L);

        ResponseEntity<Void> response = taskManagementController.resumeTask(1L);
        assertEquals(200, response.getStatusCodeValue());
        verify(taskManagementService).resumeTask(1L);
    }
}
