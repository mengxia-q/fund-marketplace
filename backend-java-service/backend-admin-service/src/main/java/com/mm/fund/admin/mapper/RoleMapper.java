package com.mm.fund.admin.mapper;

import com.mm.fund.common.entity.Role;
import com.mm.fund.common.entity.Permission;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface RoleMapper {

    List<Role> findAll();

    Role findById(Long id);

    int insert(Role role);

    int update(Role role);

    int delete(Long id);

    List<Permission> findPermissionsByRoleId(Long roleId);

    int insertRolePermission(@Param("roleId") Long roleId, @Param("permissionId") Long permissionId);

    int deleteRolePermissions(Long roleId);
}
