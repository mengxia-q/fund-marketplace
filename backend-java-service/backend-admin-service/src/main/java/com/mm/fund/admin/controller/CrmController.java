package com.mm.fund.admin.controller;

import com.mm.fund.admin.client.UserFeignClient;
import com.mm.fund.common.entity.User;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/admin/crm")
public class CrmController {

    @Autowired
    private UserFeignClient userFeignClient;

    @GetMapping("/user/{username}")
    public User getUser(@PathVariable String username) {
        return userFeignClient.getUserByUsername(username);
    }
}
