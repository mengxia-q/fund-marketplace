package com.mm.fund.admin.service;

import com.mm.fund.common.entity.Role;
import com.mm.fund.common.entity.Permission;
import java.util.List;

public interface RoleService {

    List<Role> findAll();

    Role findById(Long id);

    Role create(Role role);

    Role update(Long id, Role role);

    void delete(Long id);

    List<Permission> getPermissionsByRoleId(Long roleId);

    void assignPermissions(Long roleId, List<Long> permissionIds);
}
