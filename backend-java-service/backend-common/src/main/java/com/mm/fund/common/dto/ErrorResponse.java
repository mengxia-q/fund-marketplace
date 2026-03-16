package com.mm.fund.common.dto;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * Error response DTO
 */
@Data
public class ErrorResponse {

    private int code;
    private String message;
    private LocalDateTime timestamp;

    public ErrorResponse(String message) {
        this.message = message;
        this.code = 500;
        this.timestamp = LocalDateTime.now();
    }

    public ErrorResponse(String message, int code) {
        this.message = message;
        this.code = code;
        this.timestamp = LocalDateTime.now();
    }
    
    public void setCode(int code) {
        this.code = code;
    }
}
