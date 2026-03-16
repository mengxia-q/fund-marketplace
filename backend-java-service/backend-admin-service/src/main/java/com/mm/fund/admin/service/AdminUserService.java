package com.mm.fund.admin.service;

import com.mm.fund.admin.dto.LoginResponse;
import com.mm.fund.common.entity.AdminUser;

public interface AdminUserService {

    AdminUser register(AdminUser adminUser);

    LoginResponse login(String username, String password);

    LoginResponse refreshToken(String refreshToken);

    AdminUser findByUsername(String username);

    java.util.List<AdminUser> findAll();

    AdminUser update(Long id, AdminUser adminUser);

    void delete(Long id);

    void assignRoles(Long userId, java.util.List<Long> roleIds);
}
