package com.mm.fund.admin.service;

import com.mm.fund.admin.mapper.PermissionMapper;
import com.mm.fund.admin.service.impl.PermissionServiceImpl;
import com.mm.fund.common.entity.Permission;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class PermissionServiceTest {

    @Mock
    private PermissionMapper permissionMapper;

    @InjectMocks
    private PermissionServiceImpl permissionService;

    @Test
    void testFindAll() {
        Permission p = new Permission();
        p.setId(1L);
        when(permissionMapper.findAll()).thenReturn(Arrays.asList(p));

        List<Permission> result = permissionService.findAll();
        assertEquals(1, result.size());
        verify(permissionMapper).findAll();
    }
}
