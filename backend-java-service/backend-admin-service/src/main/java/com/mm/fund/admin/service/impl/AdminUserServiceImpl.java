package com.mm.fund.admin.service.impl;

import com.mm.fund.admin.dto.LoginResponse;
import com.mm.fund.admin.exception.InvalidRefreshTokenException;
import com.mm.fund.admin.mapper.AdminUserMapper;
import com.mm.fund.admin.service.AdminUserService;
import com.mm.fund.common.entity.AdminUser;
import com.mm.fund.common.entity.Role;
import com.mm.fund.util.JwtUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class AdminUserServiceImpl implements AdminUserService {

    @Autowired
    private AdminUserMapper adminUserMapper;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtUtil jwtUtil;

    @Override
    public AdminUser register(AdminUser adminUser) {
        if (adminUserMapper.findByUsername(adminUser.getUsername()) != null) {
            throw new RuntimeException("Username already exists");
        }
        // In a real application, you should hash the password
        adminUser.setPassword(passwordEncoder.encode(adminUser.getPassword()));
        adminUserMapper.insert(adminUser);
        return adminUser;
    }

    @Override
    public LoginResponse login(String username, String password) {
        AdminUser adminUser = adminUserMapper.findByUsername(username);
        if (adminUser == null || !passwordEncoder.matches(password, adminUser.getPassword())) {
            throw new RuntimeException("Invalid username or password");
        }

        // Generate JWT tokens with roles
        List<Role> roles = adminUserMapper.findRolesByUserId(adminUser.getId());
        List<String> authorities = new java.util.ArrayList<>();

        // Load permissions for each role and build complete hierarchy
        for (Role role : roles) {
            // Load permissions for this role
            List<com.mm.fund.common.entity.Permission> permissions = adminUserMapper
                    .findPermissionsByRoleId(role.getId());
            role.setPermissions(permissions);

            // Add role to authorities
            // Add role to authorities
            String roleKey = role.getRoleKey();
            if (!roleKey.startsWith("ROLE_")) {
                roleKey = "ROLE_" + roleKey.toUpperCase();
            } else {
                roleKey = roleKey.toUpperCase();
            }
            authorities.add(roleKey);
        }

        // Add permissions to authorities
        List<com.mm.fund.common.entity.Permission> userPermissions = adminUserMapper
                .findPermissionsByUserId(adminUser.getId());
        for (com.mm.fund.common.entity.Permission permission : userPermissions) {
            authorities.add(permission.getPermissionString());
        }

        String accessToken = jwtUtil.generateAccessToken(username, authorities);
        String refreshToken = jwtUtil.generateRefreshToken(username, authorities);

        // Create response with complete role-permission hierarchy
        adminUser.setRoles(roles); // Set roles with permissions

        LoginResponse response = new LoginResponse();
        response.setId(adminUser.getId());
        response.setUsername(adminUser.getUsername());
        response.setAccessToken(accessToken);
        response.setRefreshToken(refreshToken);
        response.setExpiryTime(LocalDateTime.now().plusMinutes(15));
        response.setUser(adminUser);

        return response;
    }

    public LoginResponse refreshToken(String refreshToken) {
        String username = jwtUtil.extractUsername(refreshToken);
        AdminUser adminUser = adminUserMapper.findByUsername(username);

        if (adminUser != null && jwtUtil.validateRefreshToken(refreshToken, username)) {
            // Generate new access token with roles and permissions
            List<com.mm.fund.common.entity.Role> roles = adminUserMapper.findRolesByUserId(adminUser.getId());
            List<String> authorities = new java.util.ArrayList<>();

            // Load permissions for each role
            for (com.mm.fund.common.entity.Role role : roles) {
                List<com.mm.fund.common.entity.Permission> permissions = adminUserMapper
                        .findPermissionsByRoleId(role.getId());
                role.setPermissions(permissions);

                String roleKey = role.getRoleKey();
                if (!roleKey.startsWith("ROLE_")) {
                    roleKey = "ROLE_" + roleKey.toUpperCase();
                } else {
                    roleKey = roleKey.toUpperCase();
                }
                authorities.add(roleKey);
            }

            // Add permissions to authorities
            List<com.mm.fund.common.entity.Permission> userPermissions = adminUserMapper
                    .findPermissionsByUserId(adminUser.getId());
            for (com.mm.fund.common.entity.Permission permission : userPermissions) {
                authorities.add(permission.getPermissionString());
            }

            String newAccessToken = jwtUtil.generateAccessToken(username, authorities);
            adminUser.setRoles(roles); // Set roles with permissions

            LoginResponse response = new LoginResponse();
            response.setId(adminUser.getId());
            response.setUsername(adminUser.getUsername());
            response.setAccessToken(newAccessToken);
            response.setRefreshToken(refreshToken); // Return the same refresh token
            response.setExpiryTime(LocalDateTime.now().plusMinutes(15)); // 15 minutes validity
            response.setUser(adminUser); // Set user details without password

            return response;
        }

        throw new InvalidRefreshTokenException("Invalid or expired refresh token");
    }

    @Override
    public AdminUser findByUsername(String username) {
        return adminUserMapper.findByUsername(username);
    }

    @Override
    public java.util.List<AdminUser> findAll() {
        return adminUserMapper.findAll();
    }

    @Override
    @Transactional
    public AdminUser update(Long id, AdminUser adminUser) {
        adminUser.setId(id);
        if (adminUser.getPassword() != null && !adminUser.getPassword().isEmpty()) {
            adminUser.setPassword(passwordEncoder.encode(adminUser.getPassword()));
        } else {
            adminUser.setPassword(null); // Don't update password if empty
        }
        adminUserMapper.update(adminUser);
        return adminUser;
    }

    @Override
    @Transactional
    public void delete(Long id) {
        adminUserMapper.deleteUserRoles(id);
        adminUserMapper.delete(id);
    }

    @Override
    @Transactional
    public void assignRoles(Long userId, java.util.List<Long> roleIds) {
        adminUserMapper.deleteUserRoles(userId);
        if (roleIds != null && !roleIds.isEmpty()) {
            for (Long roleId : roleIds) {
                adminUserMapper.insertUserRole(userId, roleId);
            }
        }
    }
}
