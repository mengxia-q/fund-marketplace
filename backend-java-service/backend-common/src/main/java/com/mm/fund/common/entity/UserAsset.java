package com.mm.fund.common.entity;

import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class UserAsset implements Serializable {

    private static final long serialVersionUID = 1L;

    private Long id;

    private Long userId;

    private String fundCode;

    private BigDecimal totalShares; // Total shares held

    private BigDecimal averageCost; // Average cost price

    private BigDecimal totalCost; // Total cost

    private BigDecimal currentValue; // Current market value

    private BigDecimal totalProfitLoss; // Accumulated profit/loss

    private BigDecimal profitLossPercentage; // Profit/loss percentage

    private LocalDateTime createTime;

    private LocalDateTime updateTime;
}
