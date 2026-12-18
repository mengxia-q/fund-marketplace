package com.mm.fund.user.service;

import com.mm.fund.common.entity.User;
import com.mm.fund.user.dto.LoginRequest;
import com.mm.fund.user.dto.LoginResponse;
import com.mm.fund.user.mapper.UserMapper;
import com.mm.fund.user.service.impl.UserServiceImpl;
import com.mm.fund.util.JwtUtil;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserServiceTest {

    @Mock
    private UserMapper userMapper;

    @Mock
    private PasswordEncoder passwordEncoder;

    @Mock
    private JwtUtil jwtUtil;

    @InjectMocks
    private UserServiceImpl userService;

    private User user;
    private LoginRequest loginRequest;

    @BeforeEach
    void setUp() {
        user = new User();
        user.setId(1L);
        user.setUsername("testuser");
        user.setPassword("password123");
        user.setEmail("test@example.com");

        loginRequest = new LoginRequest();
        loginRequest.setUsername("testuser");
        loginRequest.setPassword("password123");
    }

    @Test
    void testRegister_Success() {
        // Given
        when(userMapper.findByUsername("testuser")).thenReturn(null);
        when(passwordEncoder.encode("password123")).thenReturn("encodedPassword");
        when(userMapper.insert(any(User.class))).thenReturn(1);

        // When
        User result = userService.register(user);

        // Then
        assertNotNull(result);
        assertEquals("testuser", result.getUsername());
        verify(userMapper).findByUsername("testuser");
        verify(passwordEncoder).encode("password123");
        verify(userMapper).insert(any(User.class));
    }

    @Test
    void testRegister_UsernameExists() {
        // Given
        when(userMapper.findByUsername("testuser")).thenReturn(user);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            userService.register(user);
        });

        verify(userMapper).findByUsername("testuser");
        verify(userMapper, never()).insert(any(User.class));
    }

    @Test
    void testLogin_Success() {
        // Given
        User existingUser = new User();
        existingUser.setId(1L);
        existingUser.setUsername("testuser");
        existingUser.setPassword("encodedPassword");

        when(userMapper.findByUsername("testuser")).thenReturn(existingUser);
        when(passwordEncoder.matches("password123", "encodedPassword")).thenReturn(true);
        when(jwtUtil.generateAccessToken(anyString(), anyLong(), anyList())).thenReturn("accessToken");
        when(jwtUtil.generateRefreshToken(anyString(), anyList())).thenReturn("refreshToken");

        // When
        LoginResponse result = userService.login("testuser", "password123");

        // Then
        assertNotNull(result);
        assertEquals(1L, result.getId());
        assertEquals("testuser", result.getUsername());
        assertEquals("accessToken", result.getToken());
        assertEquals("refreshToken", result.getRefreshToken());
        verify(userMapper).findByUsername("testuser");
        verify(passwordEncoder).matches("password123", "encodedPassword");
    }

    @Test
    void testLogin_InvalidUsername() {
        // Given
        when(userMapper.findByUsername("testuser")).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            userService.login("testuser", "password123");
        });

        verify(userMapper).findByUsername("testuser");
    }

    @Test
    void testLogin_InvalidPassword() {
        // Given
        User existingUser = new User();
        existingUser.setId(1L);
        existingUser.setUsername("testuser");
        existingUser.setPassword("encodedPassword");

        when(userMapper.findByUsername("testuser")).thenReturn(existingUser);
        when(passwordEncoder.matches("password123", "encodedPassword")).thenReturn(false);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            userService.login("testuser", "password123");
        });

        verify(userMapper).findByUsername("testuser");
        verify(passwordEncoder).matches("password123", "encodedPassword");
    }

    @Test
    void testFindByUsername() {
        // Given
        when(userMapper.findByUsername("testuser")).thenReturn(user);

        // When
        User result = userService.findByUsername("testuser");

        // Then
        assertNotNull(result);
        assertEquals("testuser", result.getUsername());
        verify(userMapper).findByUsername("testuser");
    }

    @Test
    void testRefreshToken_Success() {
        // Given
        when(jwtUtil.extractUsername("validRefreshToken")).thenReturn("testuser");
        when(userMapper.findByUsername("testuser")).thenReturn(user);
        when(jwtUtil.validateRefreshToken("validRefreshToken", "testuser")).thenReturn(true);
        // The refreshed access token must keep the user id, or the AI assistant loses the caller's identity
        when(jwtUtil.generateAccessToken(eq("testuser"), eq(1L), anyList())).thenReturn("newAccessToken");

        // When
        LoginResponse result = userService.refreshToken("validRefreshToken");

        // Then
        assertNotNull(result);
        assertEquals(1L, result.getId());
        assertEquals("testuser", result.getUsername());
        assertEquals("newAccessToken", result.getToken());
        assertEquals("validRefreshToken", result.getRefreshToken());
        verify(jwtUtil).extractUsername("validRefreshToken");
        verify(userMapper).findByUsername("testuser");
        verify(jwtUtil).validateRefreshToken("validRefreshToken", "testuser");
        verify(jwtUtil).generateAccessToken(eq("testuser"), eq(1L), anyList());
    }

    @Test
    void testRefreshToken_InvalidToken() {
        // Given
        when(jwtUtil.extractUsername("invalidToken")).thenReturn("testuser");
        when(userMapper.findByUsername("testuser")).thenReturn(user);
        when(jwtUtil.validateRefreshToken("invalidToken", "testuser")).thenReturn(false);

        // When & Then
        Exception exception = assertThrows(RuntimeException.class, () -> {
            userService.refreshToken("invalidToken");
        });

        assertEquals("Invalid refresh token", exception.getMessage());
        verify(jwtUtil).extractUsername("invalidToken");
        verify(userMapper).findByUsername("testuser");
        verify(jwtUtil).validateRefreshToken("invalidToken", "testuser");
    }

    @Test
    void testRefreshToken_UserNotFound() {
        // Given
        when(jwtUtil.extractUsername("validTokenButNoUser")).thenReturn("unknownUser");
        when(userMapper.findByUsername("unknownUser")).thenReturn(null);

        // When & Then
        Exception exception = assertThrows(RuntimeException.class, () -> {
            userService.refreshToken("validTokenButNoUser");
        });

        assertEquals("Invalid refresh token", exception.getMessage());
        verify(jwtUtil).extractUsername("validTokenButNoUser");
        verify(userMapper).findByUsername("unknownUser");
        verify(jwtUtil, never()).validateRefreshToken(anyString(), anyString());
    }

    @Test
    void testFindAll() {
        // Given
        java.util.List<User> userList = java.util.List.of(user, new User());
        when(userMapper.findAll()).thenReturn(userList);

        // When
        java.util.List<User> result = userService.findAll();

        // Then
        assertNotNull(result);
        assertEquals(2, result.size());
        verify(userMapper).findAll();
    }
}