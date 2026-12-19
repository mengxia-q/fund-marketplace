package com.mm.fund.common.entity;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class AdminUser implements Serializable {

    private static final long serialVersionUID = 1L;

    private Long id;

    @NotBlank(message = "Username cannot be blank")
    private String username;

    @NotBlank(message = "Password cannot be blank")
    @Size(min = 6, max = 20, message = "Password must be between 6 and 20 characters")
    // Accepted on registration, never written to a response (it holds the password hash).
    @JsonProperty(access = JsonProperty.Access.WRITE_ONLY)
    private String password;

    // This field is not persisted in the admin_user table directly
    // It is populated from the relationship tables
    private java.util.List<Role> roles;

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}
