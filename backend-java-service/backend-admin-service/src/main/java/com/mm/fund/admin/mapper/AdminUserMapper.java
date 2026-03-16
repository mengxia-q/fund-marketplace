package com.mm.fund.admin.mapper;

import com.mm.fund.common.entity.AdminUser;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface AdminUserMapper {

    AdminUser findByUsername(String username);

    int insert(AdminUser adminUser);

    int update(AdminUser adminUser);

    int delete(Long id);

    List<AdminUser> findAll();

    int insertUserRole(@Param("userId") Long userId, @Param("roleId") Long roleId);

    int deleteUserRoles(Long userId);

    List<com.mm.fund.common.entity.Role> findRolesByUserId(Long userId);

    List<com.mm.fund.common.entity.Permission> findPermissionsByRoleId(Long roleId);

    List<com.mm.fund.common.entity.Permission> findPermissionsByUserId(Long userId);
}
