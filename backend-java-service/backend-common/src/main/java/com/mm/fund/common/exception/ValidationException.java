package com.mm.fund.common.exception;

/**
 * Parameter validation exception
 */
public class ValidationException extends BusinessException {
    
    public ValidationException(String message) {
        super(400, message);
    }
}