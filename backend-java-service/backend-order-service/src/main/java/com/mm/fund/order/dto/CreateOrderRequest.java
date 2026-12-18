package com.mm.fund.order.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import lombok.Data;

import java.math.BigDecimal;

@Data
public class CreateOrderRequest {

    // No userId field: the order is always placed for the user in the access token.

    @NotNull(message = "Fund code cannot be null")
    private String fundCode;

    @NotNull(message = "Transaction type cannot be null")
    private Integer transactionType; // 0 for BUY, 1 for SELL

    @Positive(message = "Amount must be positive for BUY orders")
    private BigDecimal amount; // For BUY orders

    @Positive(message = "Shares must be positive for SELL orders")
    private BigDecimal shares; // For SELL orders

}
