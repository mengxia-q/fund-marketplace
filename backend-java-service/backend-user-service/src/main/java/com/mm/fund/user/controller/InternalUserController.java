package com.mm.fund.user.controller;

import com.mm.fund.common.entity.User;
import com.mm.fund.user.service.UserService;
import com.mm.fund.util.InternalServiceToken;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * Service-to-service endpoint used by the admin service (customer list in the staff console).
 * It replaces the former public /public/user/list, which returned every customer to anyone.
 * Not routed by the gateway (it denies /internal/**) and rejected without the internal service token.
 */
@RestController
@RequestMapping("/internal/user")
public class InternalUserController {

    private final UserService userService;
    private final String internalToken;

    public InternalUserController(UserService userService,
                                  @Value("${internal.service-token:}") String internalToken) {
        this.userService = userService;
        this.internalToken = internalToken;
    }

    @GetMapping("/list")
    public List<User> getAllUsers(@RequestHeader(value = InternalServiceToken.HEADER, required = false) String token) {
        if (!InternalServiceToken.matches(internalToken, token)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        return userService.findAll();
    }
}
