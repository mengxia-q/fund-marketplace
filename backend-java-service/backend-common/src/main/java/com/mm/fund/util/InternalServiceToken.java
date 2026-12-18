package com.mm.fund.util;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * Shared secret for service-to-service calls (for example MCP server -> asset service).
 * Fails closed: if no token is configured, every internal call is rejected.
 */
public final class InternalServiceToken {

    public static final String HEADER = "X-Internal-Token";

    private InternalServiceToken() {
    }

    public static boolean matches(String expected, String provided) {
        if (expected == null || expected.isBlank() || provided == null) {
            return false;
        }
        return MessageDigest.isEqual(expected.getBytes(StandardCharsets.UTF_8),
                provided.getBytes(StandardCharsets.UTF_8));
    }
}
