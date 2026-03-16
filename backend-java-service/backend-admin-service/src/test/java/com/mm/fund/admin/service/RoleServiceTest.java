package com.mm.fund.admin.service;

import com.mm.fund.admin.mapper.RoleMapper;
import com.mm.fund.admin.service.impl.RoleServiceImpl;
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
import static org.mockito.Mockito.doNothing;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.mockito.Mockito.times;

@ExtendWith(MockitoExtension.class)
class RoleServiceTest {

    @Mock
    private RoleMapper roleMapper;

    @InjectMocks
    private RoleServiceImpl roleService;

    private Role role;

    @BeforeEach
    void setUp() {
        role = new Role();
        role.setId(1L);
        role.setName("ROLE_ADMIN");
    }

    @Test
    void testFindAll() {
        when(roleMapper.findAll()).thenReturn(Arrays.asList(role));

        List<Role> result = roleService.findAll();
        assertEquals(1, result.size());
        verify(roleMapper).findAll();
    }

    @Test
    void testFindById() {
        when(roleMapper.findById(1L)).thenReturn(role);

        Role result = roleService.findById(1L);
        assertNotNull(result);
        assertEquals(1L, result.getId());
        verify(roleMapper).findById(1L);
    }

    @Test
    void testCreate() {
        when(roleMapper.insert(any(Role.class))).thenReturn(1);

        Role result = roleService.create(role);
        assertNotNull(result);
        verify(roleMapper).insert(role);
    }

    @Test
    void testUpdate() {
        when(roleMapper.update(any(Role.class))).thenReturn(1);

        Role result = roleService.update(1L, role);
        assertNotNull(result);
        assertEquals(1L, result.getId());
        verify(roleMapper).update(role);
    }

    @Test
    void testDelete() {
        when(roleMapper.deleteRolePermissions(1L)).thenReturn(1);
        when(roleMapper.delete(1L)).thenReturn(1);

        roleService.delete(1L);
        verify(roleMapper).deleteRolePermissions(1L);
        verify(roleMapper).delete(1L);
    }

    @Test
    void testGetPermissionsByRoleId() {
        Permission p = new Permission();
        p.setId(1L);
        when(roleMapper.findPermissionsByRoleId(1L)).thenReturn(Arrays.asList(p));

        List<Permission> result = roleService.getPermissionsByRoleId(1L);
        assertEquals(1, result.size());
        verify(roleMapper).findPermissionsByRoleId(1L);
    }

    @Test
    void testAssignPermissions() {
        List<Long> permissionIds = Arrays.asList(1L, 2L);
        when(roleMapper.deleteRolePermissions(1L)).thenReturn(1);
        when(roleMapper.insertRolePermission(1L, 1L)).thenReturn(1);
        when(roleMapper.insertRolePermission(1L, 2L)).thenReturn(1);

        roleService.assignPermissions(1L, permissionIds);
        verify(roleMapper).deleteRolePermissions(1L);
        verify(roleMapper, times(1)).insertRolePermission(1L, 1L);
        verify(roleMapper, times(1)).insertRolePermission(1L, 2L);
    }
}
