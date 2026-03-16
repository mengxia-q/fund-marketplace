package com.mm.fund.user.controller;

import com.mm.fund.common.entity.User;
import com.mm.fund.user.dto.LoginRequest;
import com.mm.fund.user.dto.LoginResponse;
import com.mm.fund.user.service.UserService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserControllerTest {

    @Mock
    private UserService userService;

    @InjectMocks
    private UserController userController;

    @Test
    void testRegister() {
        // Given
        User inputUser = new User();
        inputUser.setUsername("testuser");
        inputUser.setPassword("password123");
        inputUser.setEmail("test@example.com");
        
        User expectedUser = new User();
        expectedUser.setId(1L);
        expectedUser.setUsername("testuser");
        
        when(userService.register(any(User.class))).thenReturn(expectedUser);

        // When
        User result = userController.register(inputUser);

        // Then
        assertNotNull(result);
        assertEquals(1L, result.getId());
        assertEquals("testuser", result.getUsername());
        verify(userService).register(any(User.class));
    }

    @Test
    void testLogin() {
        // Given
        LoginRequest loginRequest = new LoginRequest();
        loginRequest.setUsername("testuser");
        loginRequest.setPassword("password123");
        
        LoginResponse expectedResponse = new LoginResponse();
        expectedResponse.setId(1L);
        expectedResponse.setUsername("testuser");
        expectedResponse.setToken("accessToken");
        expectedResponse.setRefreshToken("refreshToken");

        when(userService.login(anyString(), anyString())).thenReturn(expectedResponse);

        // When
        LoginResponse result = userController.login(loginRequest);

        // Then
        assertNotNull(result);
        assertEquals(1L, result.getId());
        assertEquals("testuser", result.getUsername());
        assertEquals("accessToken", result.getToken());
        assertEquals("refreshToken", result.getRefreshToken());
        verify(userService).login("testuser", "password123");
    }

    @Test
    void testGetUser() {
        // Given
        User expectedUser = new User();
        expectedUser.setId(1L);
        expectedUser.setUsername("testuser");
        
        when(userService.findByUsername("testuser")).thenReturn(expectedUser);

        // When
        User result = userController.getUser("testuser");

        // Then
        assertNotNull(result);
        assertEquals(1L, result.getId());
        assertEquals("testuser", result.getUsername());
        verify(userService).findByUsername("testuser");
    }
}