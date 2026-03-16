package com.mm.fund.admin.controller;

import com.mm.fund.admin.service.RoleService;
import com.mm.fund.admin.service.PermissionService;
import com.mm.fund.common.entity.Role;
import com.mm.fund.common.entity.Permission;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/admin/role")
public class RoleController {

    @Autowired
    private RoleService roleService;

    @Autowired
    private PermissionService permissionService;

    @GetMapping("/list")
    @PreAuthorize("hasAuthority('system:view')")
    public List<Role> list() {
        return roleService.findAll();
    }

    @PostMapping("/create")
    @PreAuthorize("hasAuthority('system:edit')")
    public Role create(@RequestBody Role role) {
        return roleService.create(role);
    }

    @PutMapping("/update/{id}")
    @PreAuthorize("hasAuthority('system:edit')")
    public Role update(@PathVariable("id") Long id, @RequestBody Role role) {
        return roleService.update(id, role);
    }

    @DeleteMapping("/delete/{id}")
    @PreAuthorize("hasAuthority('system:edit')")
    public void delete(@PathVariable("id") Long id) {
        roleService.delete(id);
    }

    @GetMapping("/{id}/permissions")
    @PreAuthorize("hasAuthority('system:view')")
    public List<Permission> getPermissions(@PathVariable("id") Long id) {
        System.out.println("Getting permissions for role id: " + id);
        return roleService.getPermissionsByRoleId(id);
    }

    @PostMapping("/{id}/permissions")
    @PreAuthorize("hasAuthority('system:edit')")
    public void assignPermissions(@PathVariable("id") Long id, @RequestBody List<Long> permissionIds) {
        System.out.println("Assigning permissions for role id: " + id);
        roleService.assignPermissions(id, permissionIds);
    }

    @GetMapping("/permissions/list")
    @PreAuthorize("hasAuthority('system:view')")
    public List<Permission> listPermissions() {
        return permissionService.findAll();
    }
}
