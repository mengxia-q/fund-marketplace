package com.mm.fund.admin.service.impl;

import com.mm.fund.admin.mapper.RoleMapper;
import com.mm.fund.admin.service.RoleService;
import com.mm.fund.common.entity.Role;
import com.mm.fund.common.entity.Permission;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class RoleServiceImpl implements RoleService {

    @Autowired
    private RoleMapper roleMapper;

    @Override
    public List<Role> findAll() {
        return roleMapper.findAll();
    }

    @Override
    public Role findById(Long id) {
        return roleMapper.findById(id);
    }

    @Override
    @Transactional
    public Role create(Role role) {
        roleMapper.insert(role);
        return role;
    }

    @Override
    @Transactional
    public Role update(Long id, Role role) {
        role.setId(id);
        roleMapper.update(role);
        return role;
    }

    @Override
    @Transactional
    public void delete(Long id) {
        roleMapper.deleteRolePermissions(id);
        roleMapper.delete(id);
    }

    @Override
    public List<Permission> getPermissionsByRoleId(Long roleId) {
        return roleMapper.findPermissionsByRoleId(roleId);
    }

    @Override
    @Transactional
    public void assignPermissions(Long roleId, List<Long> permissionIds) {
        roleMapper.deleteRolePermissions(roleId);
        if (permissionIds != null && !permissionIds.isEmpty()) {
            for (Long permissionId : permissionIds) {
                roleMapper.insertRolePermission(roleId, permissionId);
            }
        }
    }
}
