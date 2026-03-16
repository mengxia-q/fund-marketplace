package com.mm.fund.common.constant;

/**
 * Error code enumeration
 */
public enum ErrorCode {
    
    // Common errors
    SUCCESS(200, "Operation successful"),
    SYSTEM_ERROR(500, "System internal error"),
    PARAM_ERROR(400, "Parameter error"),
    UNAUTHORIZED(401, "Unauthorized"),
    FORBIDDEN(403, "Forbidden"),
    NOT_FOUND(404, "Resource not found"),
    
    // Business errors
    FUND_NOT_FOUND(10001, "Fund product not found"),
    USER_NOT_FOUND(10002, "User not found"),
    ORDER_NOT_FOUND(10003, "Order not found"),
    INSUFFICIENT_BALANCE(10004, "Insufficient balance"),
    INVALID_TRANSACTION_TYPE(10005, "Invalid transaction type"),
    FUND_NET_VALUE_UNAVAILABLE(10006, "Fund net value unavailable");

    private final int code;
    private final String message;

    ErrorCode(int code, String message) {
        this.code = code;
        this.message = message;
    }

    public int getCode() {
        return code;
    }

    public String getMessage() {
        return message;
    }
}