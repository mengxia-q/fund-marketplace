package com.mm.fund.asset.dto;

import com.mm.fund.common.entity.UserAsset;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;

@Data
@NoArgsConstructor
public class UserAssetDetailDto extends UserAsset {

    private String fundName;
    private BigDecimal currentNetValue;
    private BigDecimal currentValue; // Market value
    private BigDecimal totalProfitLoss; // Accumulated profit/loss
    private BigDecimal profitLossPercentage; // Profit/loss percentage

}
