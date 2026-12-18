package com.mm.fund.admin.controller;

import com.mm.fund.admin.client.UserFeignClient;
import com.mm.fund.admin.dto.LoginRequest;
import com.mm.fund.admin.dto.LoginResponse;
import com.mm.fund.admin.dto.RefreshTokenRequest;
import com.mm.fund.admin.service.AdminUserService;
import com.mm.fund.common.entity.AdminUser;
import com.mm.fund.common.entity.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.core.Authentication;

import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class AdminUserControllerTest {

    @Mock
    private AdminUserService adminUserService;

    @Mock
    private UserFeignClient userFeignClient;

    @Mock
    private Authentication authentication;

    @InjectMocks
    private AdminUserController adminUserController;

    private AdminUser adminUser;

    @BeforeEach
    void setUp() {
        adminUser = new AdminUser();
        adminUser.setId(1L);
        adminUser.setUsername("admin");
    }

    @Test
    void testRegister() {
        when(adminUserService.register(any(AdminUser.class))).thenReturn(adminUser);
        AdminUser result = adminUserController.register(adminUser);
        assertNotNull(result);
        assertEquals("admin", result.getUsername());
        verify(adminUserService).register(adminUser);
    }

    @Test
    void testLogin() {
        LoginRequest request = new LoginRequest();
        request.setUsername("admin");
        request.setPassword("password");

        LoginResponse response = new LoginResponse();
        response.setAccessToken("token123");

        when(adminUserService.login("admin", "password")).thenReturn(response);

        LoginResponse result = adminUserController.login(request);
        assertNotNull(result);
        assertEquals("token123", result.getAccessToken());
        verify(adminUserService).login("admin", "password");
    }

    @Test
    void testRefreshToken() {
        RefreshTokenRequest request = new RefreshTokenRequest();
        request.setRefreshToken("refresh");

        LoginResponse response = new LoginResponse();
        response.setAccessToken("new-token");

        when(adminUserService.refreshToken("refresh")).thenReturn(response);

        LoginResponse result = adminUserController.refreshToken(request);
        assertNotNull(result);
        assertEquals("new-token", result.getAccessToken());
        verify(adminUserService).refreshToken("refresh");
    }

    @Test
    void testGetCurrentUser() {
        when(authentication.getName()).thenReturn("admin");
        when(adminUserService.findByUsername("admin")).thenReturn(adminUser);

        AdminUser result = adminUserController.getCurrentUser(authentication);
        assertNotNull(result);
        assertEquals("admin", result.getUsername());
        verify(adminUserService).findByUsername("admin");
    }

    @Test
    void testGetAllAdminUsers() {
        List<AdminUser> users = Arrays.asList(adminUser);
        when(adminUserService.findAll()).thenReturn(users);

        List<AdminUser> result = adminUserController.getAllAdminUsers();
        assertEquals(1, result.size());
        verify(adminUserService).findAll();
    }

    @Test
    void testGetAllCustomerUsers() {
        User user = new User();
        user.setId(1L);
        List<User> users = Arrays.asList(user);
        when(userFeignClient.getAllUsers(any())).thenReturn(users);

        List<User> result = adminUserController.getAllCustomerUsers();
        assertEquals(1, result.size());
        verify(userFeignClient).getAllUsers(any());
    }

    @Test
    void testCreate() {
        when(adminUserService.register(any(AdminUser.class))).thenReturn(adminUser);
        AdminUser result = adminUserController.create(adminUser);
        assertNotNull(result);
        verify(adminUserService).register(adminUser);
    }

    @Test
    void testUpdate() {
        when(adminUserService.update(eq(1L), any(AdminUser.class))).thenReturn(adminUser);
        AdminUser result = adminUserController.update(1L, adminUser);
        assertNotNull(result);
        verify(adminUserService).update(1L, adminUser);
    }

    @Test
    void testDelete() {
        doNothing().when(adminUserService).delete(1L);
        adminUserController.delete(1L);
        verify(adminUserService).delete(1L);
    }

    @Test
    void testAssignRoles() {
        List<Long> roleIds = Arrays.asList(1L, 2L);
        doNothing().when(adminUserService).assignRoles(1L, roleIds);
        adminUserController.assignRoles(1L, roleIds);
        verify(adminUserService).assignRoles(1L, roleIds);
    }
}
