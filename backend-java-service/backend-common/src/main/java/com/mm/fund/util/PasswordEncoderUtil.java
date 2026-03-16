package com.mm.fund.util;

import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

public class PasswordEncoderUtil {
    public static void main(String[] args) {
        BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();

        // Generate password for default admin user
        String rawPassword = "admin"; // Or other password you want
        String encodedPassword = encoder.encode(rawPassword);

        System.out.println("原始密码: " + rawPassword);
        System.out.println("加密后密码: " + encodedPassword);

        // Generate INSERT statement
        System.out.println("\nSQL INSERT 语句:");
        System.out.println("INSERT INTO admin_user (username, password, create_time, update_time) VALUES ('admin', '"
                + encodedPassword + "', NOW(), NOW());");
    }
}