package com.mm.fund.admin.client;

import com.mm.fund.common.entity.User;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

@FeignClient("backend-user-service")
public interface UserFeignClient {

    @GetMapping("/public/user/{username}")
    User getUserByUsername(@PathVariable("username") String username);

    @GetMapping("/public/user/list")
    java.util.List<User> getAllUsers();
}
