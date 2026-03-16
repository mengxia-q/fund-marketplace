package com.mm.fund.admin.service.impl;

import com.mm.fund.admin.mapper.PermissionMapper;
import com.mm.fund.admin.service.PermissionService;
import com.mm.fund.common.entity.Permission;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class PermissionServiceImpl implements PermissionService {

    @Autowired
    private PermissionMapper permissionMapper;

    @Override
    public List<Permission> findAll() {
        return permissionMapper.findAll();
    }
}
