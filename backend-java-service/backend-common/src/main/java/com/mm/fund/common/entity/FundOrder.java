package com.mm.fund.common.entity;

import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class FundOrder implements Serializable {

    private static final long serialVersionUID = 1L;

    private String id;

    private Long userId;

    private String fundCode;

    private BigDecimal amount; // For BUY orders, this is the investment amount

    private Integer transactionType; // 0 for BUY, 1 for SELL

    private BigDecimal shares; // For SELL orders, this is the number of shares to sell

    private BigDecimal transactionPrice; // The net value at which the transaction was confirmed

    private BigDecimal confirmedAmount; // The final amount confirmed

    private String status; // e.g., 'PENDING_PAYMENT', 'PAID_PROCESSING', 'CONFIRMED'

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}
