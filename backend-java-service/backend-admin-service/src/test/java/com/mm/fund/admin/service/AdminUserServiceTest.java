package com.mm.fund.admin.service;

import com.mm.fund.admin.dto.LoginResponse;
import com.mm.fund.admin.mapper.AdminUserMapper;
import com.mm.fund.admin.service.impl.AdminUserServiceImpl;
import com.mm.fund.common.entity.AdminUser;
import com.mm.fund.util.JwtUtil;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.time.LocalDateTime;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class AdminUserServiceTest {

    @Mock
    private AdminUserMapper adminUserMapper;

    @Mock
    private PasswordEncoder passwordEncoder;

    @Mock
    private RedisTemplate<String, Object> redisTemplate;

    @Mock
    private JwtUtil jwtUtil;

    @InjectMocks
    private AdminUserServiceImpl adminUserService;

    private AdminUser adminUser;

    @BeforeEach
    void setUp() {
        adminUser = new AdminUser();
        adminUser.setId(1L);
        adminUser.setUsername("admin");
        adminUser.setPassword("password123");
    }

    @Test
    void testRegister_Success() {
        // Given
        when(adminUserMapper.findByUsername("admin")).thenReturn(null);
        when(passwordEncoder.encode("password123")).thenReturn("encodedPassword");
        when(adminUserMapper.insert(any(AdminUser.class))).thenReturn(1);

        // When
        AdminUser result = adminUserService.register(adminUser);

        // Then
        assertNotNull(result);
        assertEquals("admin", result.getUsername());
        verify(adminUserMapper).findByUsername("admin");
        verify(passwordEncoder).encode("password123");
        verify(adminUserMapper).insert(any(AdminUser.class));
    }

    @Test
    void testRegister_UsernameExists() {
        // Given
        when(adminUserMapper.findByUsername("admin")).thenReturn(adminUser);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            adminUserService.register(adminUser);
        });

        verify(adminUserMapper).findByUsername("admin");
        verify(adminUserMapper, never()).insert(any(AdminUser.class));
    }

    @Test
    void testLogin_Success() {
        // Given
        AdminUser existingUser = new AdminUser();
        existingUser.setId(1L);
        existingUser.setUsername("admin");
        existingUser.setPassword("encodedPassword");
        
        when(adminUserMapper.findByUsername("admin")).thenReturn(existingUser);
        when(passwordEncoder.matches("password123", "encodedPassword")).thenReturn(true);
        when(jwtUtil.generateAccessToken(anyString(), any(List.class))).thenReturn("accessToken");
        when(jwtUtil.generateRefreshToken(anyString(), any(List.class))).thenReturn("refreshToken");

        // When
        LoginResponse result = adminUserService.login("admin", "password123");

        // Then
        assertNotNull(result);
        assertEquals(1L, result.getId());
        assertEquals("admin", result.getUsername());
        assertEquals("accessToken", result.getAccessToken());
        assertEquals("refreshToken", result.getRefreshToken());
        verify(adminUserMapper).findByUsername("admin");
        verify(passwordEncoder).matches("password123", "encodedPassword");
    }

    @Test
    void testLogin_InvalidUsername() {
        // Given
        when(adminUserMapper.findByUsername("admin")).thenReturn(null);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            adminUserService.login("admin", "password123");
        });

        verify(adminUserMapper).findByUsername("admin");
    }

    @Test
    void testLogin_InvalidPassword() {
        // Given
        AdminUser existingUser = new AdminUser();
        existingUser.setId(1L);
        existingUser.setUsername("admin");
        existingUser.setPassword("encodedPassword");
        
        when(adminUserMapper.findByUsername("admin")).thenReturn(existingUser);
        when(passwordEncoder.matches("password123", "encodedPassword")).thenReturn(false);

        // When & Then
        assertThrows(RuntimeException.class, () -> {
            adminUserService.login("admin", "password123");
        });

        verify(adminUserMapper).findByUsername("admin");
        verify(passwordEncoder).matches("password123", "encodedPassword");
    }

    @Test
    void testFindAll() {
        // Given
        List<AdminUser> expectedUsers = Arrays.asList(adminUser);
        when(adminUserMapper.findAll()).thenReturn(expectedUsers);

        // When
        List<AdminUser> result = adminUserService.findAll();

        // Then
        assertEquals(1, result.size());
        assertEquals("admin", result.get(0).getUsername());
        verify(adminUserMapper).findAll();
    }
}