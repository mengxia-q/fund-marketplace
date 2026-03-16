package com.mm.fund.user.dto;

import com.mm.fund.common.entity.User;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.Map;

@Data
public class LoginResponse {
    private Long id;
    private String username;
    private String token; // JWT token
    private String refreshToken;
    private LocalDateTime expiryTime;
    private Map<String, Object> metadata; // Additional metadata for OAuth2 guidance

    // Create response object from User (excluding password)
    public static LoginResponse fromUser(User user, String token, String refreshToken, LocalDateTime expiryTime) {
        LoginResponse response = new LoginResponse();
        response.setId(user.getId());
        response.setUsername(user.getUsername());
        response.setToken(token);
        response.setRefreshToken(refreshToken);
        response.setExpiryTime(expiryTime);
        return response;
    }
}