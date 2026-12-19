package com.mm.fund.admin.controller;

import com.mm.fund.admin.dto.LoginRequest;
import com.mm.fund.admin.dto.LoginResponse;
import com.mm.fund.admin.dto.RefreshTokenRequest;
import com.mm.fund.admin.service.AdminUserService;
import com.mm.fund.common.entity.AdminUser;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/admin/user")
@Validated
public class AdminUserController {

    @Autowired
    private AdminUserService adminUserService;

    @PostMapping("/register")
    // This endpoint is now redundant and should be public or removed.
    public AdminUser register(@Valid @RequestBody AdminUser adminUser) {
        return adminUserService.register(adminUser);
    }

    @PostMapping("/login")
    // This endpoint is now redundant and should be public or removed.
    public LoginResponse login(@Valid @RequestBody LoginRequest loginRequest) {
        return adminUserService.login(loginRequest.getUsername(), loginRequest.getPassword());
    }

    @PostMapping("/refresh")
    public LoginResponse refreshToken(@Valid @RequestBody RefreshTokenRequest request) {
        return adminUserService.refreshToken(request.getRefreshToken());
    }

    @GetMapping("/me")
    @PreAuthorize("isAuthenticated()")
    public AdminUser getCurrentUser(Authentication authentication) {
        return adminUserService.findByUsername(authentication.getName());
    }

    // Example of a secured endpoint
    @Autowired
    private com.mm.fund.admin.client.UserFeignClient userFeignClient;

    @org.springframework.beans.factory.annotation.Value("${internal.service-token:}")
    private String internalServiceToken;

    // Admin User Management
    @GetMapping("/admin-list")
    @PreAuthorize("hasAuthority('user:view')")
    public java.util.List<AdminUser> getAllAdminUsers() {
        return adminUserService.findAll();
    }

    // Customer User Management (CRM)
    @GetMapping("/customer-list")
    @PreAuthorize("hasAuthority('user:view')")
    public java.util.List<com.mm.fund.common.entity.User> getAllCustomerUsers() {
        return userFeignClient.getAllUsers(internalServiceToken);
    }

    @PostMapping("/create")
    @PreAuthorize("hasAuthority('user:edit')")
    public AdminUser create(@RequestBody AdminUser adminUser) {
        return adminUserService.register(adminUser);
    }

    @PutMapping("/update/{id}")
    @PreAuthorize("hasAuthority('user:edit')")
    public AdminUser update(@PathVariable("id") Long id, @RequestBody AdminUser adminUser) {
        return adminUserService.update(id, adminUser);
    }

    @DeleteMapping("/delete/{id}")
    @PreAuthorize("hasAuthority('user:edit')")
    public void delete(@PathVariable("id") Long id) {
        adminUserService.delete(id);
    }

    @PostMapping("/{id}/roles")
    @PreAuthorize("hasAuthority('user:edit')")
    public void assignRoles(@PathVariable("id") Long id, @RequestBody java.util.List<Long> roleIds) {
        adminUserService.assignRoles(id, roleIds);
    }
}