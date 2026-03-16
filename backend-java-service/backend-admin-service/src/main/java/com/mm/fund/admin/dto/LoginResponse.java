package com.mm.fund.admin.dto;

import com.mm.fund.common.entity.AdminUser;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.Map;

@Data
public class LoginResponse {
    private Long id;
    private String username;
    private String accessToken; // JWT token
    private String refreshToken;
    private LocalDateTime expiryTime;
    private AdminUser user; // Include user object to match frontend expectations
    private Map<String, Object> metadata; // Additional metadata for OAuth2 guidance

    // Create response object from AdminUser (excluding password)
    public static LoginResponse fromAdminUser(AdminUser user, String accessToken, String refreshToken,
            LocalDateTime expiryTime) {
        LoginResponse response = new LoginResponse();
        response.setAccessToken(accessToken);
        response.setRefreshToken(refreshToken);
        response.setExpiryTime(expiryTime);

        // Create a copy of user without sensitive information
        AdminUser userCopy = new AdminUser();
        userCopy.setId(user.getId());
        userCopy.setUsername(user.getUsername());
        userCopy.setRoles(user.getRoles());
        userCopy.setCreateTime(user.getCreateTime());
        userCopy.setUpdateTime(user.getUpdateTime());
        response.setUser(userCopy);

        return response;
    }
}