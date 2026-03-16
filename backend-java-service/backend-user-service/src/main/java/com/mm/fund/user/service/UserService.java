package com.mm.fund.user.service;

import com.mm.fund.user.dto.LoginResponse;
import com.mm.fund.common.entity.User;

public interface UserService {

    User register(User user);

    LoginResponse login(String username, String password);

    LoginResponse refreshToken(String refreshToken);

    User findByUsername(String username);

    java.util.List<User> findAll();
}
