package com.mm.fund.asset.dto;

import lombok.Data;

import java.math.BigDecimal;

/**
 * User Total Asset DTO
 * Used to return user's total assets, total profit/loss, etc.
 */
@Data
public class UserTotalAssetDto {

    private Long userId; // User ID

    private BigDecimal totalAssets; // Total assets (current market value)

    private BigDecimal totalCost; // Total cost

    private BigDecimal totalProfitLoss; // Total profit/loss

    private BigDecimal profitLossPercentage; // Total profit/loss percentage

    private Integer fundCount; // Number of funds held

    private BigDecimal totalInvestment; // Total investment amount

    /**
     * Calculate profit/loss percentage
     */
    public void calculateProfitLossPercentage() {
        if (totalCost != null && totalCost.compareTo(BigDecimal.ZERO) != 0) {
            this.profitLossPercentage = totalProfitLoss
                    .divide(totalCost, 4, BigDecimal.ROUND_HALF_UP)
                    .multiply(BigDecimal.valueOf(100));
        } else {
            this.profitLossPercentage = BigDecimal.ZERO;
        }
    }
}