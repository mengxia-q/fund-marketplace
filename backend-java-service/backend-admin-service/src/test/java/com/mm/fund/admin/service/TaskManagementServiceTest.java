package com.mm.fund.admin.service;

import com.mm.fund.admin.client.TaskServiceFeignClient;
import com.mm.fund.admin.mapper.ScheduledTaskMapper;
import com.mm.fund.admin.service.impl.TaskManagementServiceImpl;
import com.mm.fund.common.dto.ScheduleJobRequest;
import com.mm.fund.common.entity.ScheduledTask;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.ResponseEntity;

import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;
import static org.mockito.Mockito.doNothing;

@ExtendWith(MockitoExtension.class)
class TaskManagementServiceTest {

    @Mock
    private ScheduledTaskMapper scheduledTaskMapper;

    @Mock
    private TaskServiceFeignClient taskServiceFeignClient;

    @InjectMocks
    private TaskManagementServiceImpl taskManagementService;

    private ScheduledTask task;

    @BeforeEach
    void setUp() {
        task = new ScheduledTask();
        task.setId(1L);
        task.setJobName("testJob");
        task.setJobGroup("testGroup");
        task.setCronExpression("0 0 1 * * ?");
        task.setKafkaTopic("TEST_TOPIC");
        task.setKafkaMessage("test message");
        task.setStatus("ACTIVE");
    }

    @Test
    void testGetAllTasks() {
        // Given
        List<ScheduledTask> tasks = Arrays.asList(task);
        when(scheduledTaskMapper.findAll()).thenReturn(tasks);

        // When
        List<ScheduledTask> result = taskManagementService.getAllTasks();

        // Then
        assertEquals(1, result.size());
        assertEquals("testJob", result.get(0).getJobName());
        verify(scheduledTaskMapper).findAll();
    }

    @Test
    void testGetTaskById() {
        // Given
        when(scheduledTaskMapper.findById(1L)).thenReturn(task);

        // When
        ScheduledTask result = taskManagementService.getTaskById(1L);

        // Then
        assertNotNull(result);
        assertEquals("testJob", result.getJobName());
        verify(scheduledTaskMapper).findById(1L);
    }

    @Test
    void testGetTaskById_NotFound() {
        // Given
        when(scheduledTaskMapper.findById(999L)).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.getTaskById(999L);
        });
        verify(scheduledTaskMapper).findById(999L);
    }

    @Test
    void testCreateTask() {
        // Given
        doNothing().when(scheduledTaskMapper).insert(any(ScheduledTask.class));
        when(taskServiceFeignClient.scheduleJob(any(ScheduleJobRequest.class)))
                .thenReturn(ResponseEntity.ok("Job scheduled successfully"));

        // When
        ScheduledTask result = taskManagementService.createTask(task);

        // Then
        assertNotNull(result);
        assertEquals("ACTIVE", result.getStatus());
        verify(scheduledTaskMapper).insert(any(ScheduledTask.class));
        verify(taskServiceFeignClient).scheduleJob(any(ScheduleJobRequest.class));
    }

    @Test
    void testUpdateTask() {
        // Given
        ScheduledTask existingTask = new ScheduledTask();
        existingTask.setId(1L);
        existingTask.setJobName("oldJob");
        existingTask.setJobGroup("oldGroup");
        existingTask.setCronExpression("0 0 2 * * ?");
        existingTask.setStatus("ACTIVE");
        
        when(scheduledTaskMapper.findById(1L)).thenReturn(existingTask);
        when(taskServiceFeignClient.deleteJob(eq("oldGroup"), eq("oldJob")))
                .thenReturn(ResponseEntity.ok("Job deleted successfully"));
        when(taskServiceFeignClient.scheduleJob(any(ScheduleJobRequest.class)))
                .thenReturn(ResponseEntity.ok("Job scheduled successfully"));

        // When
        ScheduledTask result = taskManagementService.updateTask(task);

        // Then
        assertNotNull(result);
        assertEquals("testJob", result.getJobName());
        verify(scheduledTaskMapper).findById(1L);
        verify(taskServiceFeignClient).deleteJob(eq("oldGroup"), eq("oldJob"));
        verify(scheduledTaskMapper).update(any(ScheduledTask.class));
        verify(taskServiceFeignClient).scheduleJob(any(ScheduleJobRequest.class));
    }

    @Test
    void testUpdateTask_NotFound() {
        // Given - Create a different task object with ID 999 to simulate not finding it
        ScheduledTask nonExistentTask = new ScheduledTask();
        nonExistentTask.setId(999L);
        nonExistentTask.setJobName("nonExistentJob");
        when(scheduledTaskMapper.findById(999L)).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.updateTask(nonExistentTask);
        });
        verify(scheduledTaskMapper).findById(999L);
    }

    @Test
    void testDeleteTask() {
        // Given
        when(scheduledTaskMapper.findById(1L)).thenReturn(task);

        // When
        taskManagementService.deleteTask(1L);

        // Then
        verify(taskServiceFeignClient).deleteJob(eq("testGroup"), eq("testJob"));
        verify(scheduledTaskMapper).delete(1L);
    }

    @Test
    void testDeleteTask_NotFound() {
        // Given
        when(scheduledTaskMapper.findById(999L)).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.deleteTask(999L);
        });
        verify(scheduledTaskMapper).findById(999L);
        verify(taskServiceFeignClient, never()).deleteJob(anyString(), anyString());
        verify(scheduledTaskMapper, never()).delete(anyLong());
    }

    @Test
    void testPauseTask() {
        // Given
        task.setStatus("ACTIVE");
        when(scheduledTaskMapper.findById(1L)).thenReturn(task);

        // When
        taskManagementService.pauseTask(1L);

        // Then
        verify(scheduledTaskMapper).findById(1L);
        verify(scheduledTaskMapper).update(any(ScheduledTask.class));
        verify(taskServiceFeignClient).pauseJob(eq("testGroup"), eq("testJob"));
        
        // Verify that the task status was updated to PAUSED
        ArgumentCaptor<ScheduledTask> captor = ArgumentCaptor.forClass(ScheduledTask.class);
        verify(scheduledTaskMapper).update(captor.capture());
        assertEquals("PAUSED", captor.getValue().getStatus());
    }

    @Test
    void testPauseTask_Inactive() {
        // Given
        task.setStatus("INACTIVE");  // Task is not ACTIVE
        when(scheduledTaskMapper.findById(1L)).thenReturn(task);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.pauseTask(1L);
        });
        verify(scheduledTaskMapper).findById(1L);
        verify(taskServiceFeignClient, never()).pauseJob(anyString(), anyString());
    }

    @Test
    void testPauseTask_NotFound() {
        // Given
        when(scheduledTaskMapper.findById(999L)).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.pauseTask(999L);
        });
        verify(scheduledTaskMapper).findById(999L);
        verify(taskServiceFeignClient, never()).pauseJob(anyString(), anyString());
    }

    @Test
    void testResumeTask() {
        // Given
        task.setStatus("PAUSED");
        when(scheduledTaskMapper.findById(1L)).thenReturn(task);

        // When
        taskManagementService.resumeTask(1L);

        // Then
        verify(scheduledTaskMapper).findById(1L);
        verify(scheduledTaskMapper).update(any(ScheduledTask.class));
        verify(taskServiceFeignClient).resumeJob(eq("testGroup"), eq("testJob"));
        
        // Verify that the task status was updated to ACTIVE
        ArgumentCaptor<ScheduledTask> captor = ArgumentCaptor.forClass(ScheduledTask.class);
        verify(scheduledTaskMapper).update(captor.capture());
        assertEquals("ACTIVE", captor.getValue().getStatus());
    }

    @Test
    void testResumeTask_NotPaused() {
        // Given
        task.setStatus("ACTIVE");  // Task is not PAUSED
        when(scheduledTaskMapper.findById(1L)).thenReturn(task);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.resumeTask(1L);
        });
        verify(scheduledTaskMapper).findById(1L);
        verify(taskServiceFeignClient, never()).resumeJob(anyString(), anyString());
    }

    @Test
    void testResumeTask_NotFound() {
        // Given
        when(scheduledTaskMapper.findById(999L)).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            taskManagementService.resumeTask(999L);
        });
        verify(scheduledTaskMapper).findById(999L);
        verify(taskServiceFeignClient, never()).resumeJob(anyString(), anyString());
    }
}