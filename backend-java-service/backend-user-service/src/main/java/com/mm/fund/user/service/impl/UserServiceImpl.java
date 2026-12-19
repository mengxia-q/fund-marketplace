package com.mm.fund.user.service.impl;

import com.mm.fund.common.entity.User;
import com.mm.fund.user.dto.LoginResponse;
import com.mm.fund.user.mapper.UserMapper;
import com.mm.fund.user.service.UserService;
import com.mm.fund.util.JwtUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
public class UserServiceImpl implements UserService {

    @Autowired
    private UserMapper userMapper;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtUtil jwtUtil;

    @Override
    public User register(User user) {
        // Basic validation
        if (userMapper.findByUsername(user.getUsername()) != null) {
            throw new RuntimeException("Username already exists");
        }
        // In a real application, you should hash the password
        user.setPassword(passwordEncoder.encode(user.getPassword()));
        userMapper.insert(user);
        return user;
    }

    @Override
    public LoginResponse login(String username, String password) {
        User user = userMapper.findByUsername(username);
        if (user == null || !passwordEncoder.matches(password, user.getPassword())) {
            throw new RuntimeException("Invalid username or password");
        }

        // Generate JWT tokens
        String accessToken = jwtUtil.generateAccessToken(username, user.getId(), List.of("user"));
        String refreshToken = jwtUtil.generateRefreshToken(username, List.of("user"));

        // Create response
        LoginResponse response = new LoginResponse();
        response.setId(user.getId());
        response.setUsername(user.getUsername());
        response.setToken(accessToken);
        response.setRefreshToken(refreshToken);
        response.setExpiryTime(LocalDateTime.now().plusMinutes(15)); // 15 minutes as per access token expiration

        return response;
    }

    @Override
    public LoginResponse refreshToken(String refreshToken) {
        String username = jwtUtil.extractUsername(refreshToken);
        User user = userMapper.findByUsername(username);

        if (user != null && jwtUtil.validateRefreshToken(refreshToken, username)) {
            // Generate new access token with the same refresh token
            String newAccessToken = jwtUtil.generateAccessToken(username, user.getId(), List.of("user"));

            LoginResponse response = new LoginResponse();
            response.setId(user.getId());
            response.setUsername(user.getUsername());
            response.setToken(newAccessToken);
            response.setRefreshToken(refreshToken); // Return the same refresh token
            response.setExpiryTime(LocalDateTime.now().plusMinutes(15)); // 15 minutes validity

            return response;
        }

        throw new RuntimeException("Invalid refresh token");
    }

    @Override
    public User findByUsername(String username) {
        return userMapper.findByUsername(username);
    }

    @Override
    public java.util.List<User> findAll() {
        return userMapper.findAll();
    }
}
