package com.mm.fund.admin.controller;

import com.mm.fund.admin.service.PermissionService;
import com.mm.fund.admin.service.RoleService;
import com.mm.fund.common.entity.Permission;
import com.mm.fund.common.entity.Role;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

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
class RoleControllerTest {

    @Mock
    private RoleService roleService;

    @Mock
    private PermissionService permissionService;

    @InjectMocks
    private RoleController roleController;

    private Role role;

    @BeforeEach
    void setUp() {
        role = new Role();
        role.setId(1L);
        role.setName("ROLE_ADMIN");
    }

    @Test
    void testList() {
        when(roleService.findAll()).thenReturn(Arrays.asList(role));

        List<Role> result = roleController.list();
        assertEquals(1, result.size());
        verify(roleService).findAll();
    }

    @Test
    void testCreate() {
        when(roleService.create(any(Role.class))).thenReturn(role);

        Role result = roleController.create(role);
        assertNotNull(result);
        verify(roleService).create(role);
    }

    @Test
    void testUpdate() {
        when(roleService.update(eq(1L), any(Role.class))).thenReturn(role);

        Role result = roleController.update(1L, role);
        assertNotNull(result);
        verify(roleService).update(1L, role);
    }

    @Test
    void testDelete() {
        doNothing().when(roleService).delete(1L);

        roleController.delete(1L);
        verify(roleService).delete(1L);
    }

    @Test
    void testGetPermissions() {
        Permission p = new Permission();
        p.setId(1L);
        when(roleService.getPermissionsByRoleId(1L)).thenReturn(Arrays.asList(p));

        List<Permission> result = roleController.getPermissions(1L);
        assertEquals(1, result.size());
        verify(roleService).getPermissionsByRoleId(1L);
    }

    @Test
    void testAssignPermissions() {
        List<Long> permissionIds = Arrays.asList(1L, 2L);
        doNothing().when(roleService).assignPermissions(1L, permissionIds);

        roleController.assignPermissions(1L, permissionIds);
        verify(roleService).assignPermissions(1L, permissionIds);
    }

    @Test
    void testListPermissions() {
        Permission p = new Permission();
        p.setId(1L);
        when(permissionService.findAll()).thenReturn(Arrays.asList(p));

        List<Permission> result = roleController.listPermissions();
        assertEquals(1, result.size());
        verify(permissionService).findAll();
    }
}
