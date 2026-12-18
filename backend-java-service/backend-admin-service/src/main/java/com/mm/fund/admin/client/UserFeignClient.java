package com.mm.fund.admin.client;

import com.mm.fund.common.entity.User;
import com.mm.fund.util.InternalServiceToken;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;

@FeignClient("backend-user-service")
public interface UserFeignClient {

    @GetMapping("/public/user/{username}")
    User getUserByUsername(@PathVariable("username") String username);

    /** Internal endpoint: the caller passes the shared service token. */
    @GetMapping("/internal/user/list")
    java.util.List<User> getAllUsers(@RequestHeader(InternalServiceToken.HEADER) String internalToken);
}
