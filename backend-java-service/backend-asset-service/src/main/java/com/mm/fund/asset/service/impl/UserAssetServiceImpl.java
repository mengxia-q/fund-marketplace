package com.mm.fund.asset.service.impl;

import com.mm.fund.asset.client.ProductFeignClient;
import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.dto.UserTotalAssetDto;
import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.asset.service.UserAssetService;
import com.mm.fund.common.constant.TransactionType;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.common.entity.UserAsset;
import org.springframework.beans.BeanUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;
import java.util.stream.Collectors;

@Service
public class UserAssetServiceImpl implements UserAssetService {

    private static final Logger log = LoggerFactory.getLogger(UserAssetServiceImpl.class);

    @Autowired
    private UserAssetMapper userAssetMapper;

    @Autowired
    private ProductFeignClient productFeignClient;

    @Override
    public List<UserAssetDetailDto> getUserAssetsWithPnl(Long userId) {
        List<UserAsset> userAssets = userAssetMapper.findByUserId(userId);

        return userAssets.stream().map(asset -> {
            UserAssetDetailDto dto = new UserAssetDetailDto();
            BeanUtils.copyProperties(asset, dto);

            // Get latest product info
            FundProduct product = productFeignClient.getProductByCode(asset.getFundCode());

            if (product != null && product.getNetValue() != null) {
                BigDecimal currentNetValue = product.getNetValue();
                BigDecimal currentValue = asset.getTotalShares().multiply(currentNetValue);
                BigDecimal totalProfitLoss = currentValue.subtract(asset.getTotalCost());

                dto.setFundName(product.getName());
                dto.setCurrentNetValue(currentNetValue);
                dto.setCurrentValue(currentValue);
                dto.setTotalProfitLoss(totalProfitLoss);

                if (asset.getTotalCost().compareTo(BigDecimal.ZERO) > 0) {
                    BigDecimal profitLossPercentage = totalProfitLoss
                            .divide(asset.getTotalCost(), 4, RoundingMode.HALF_UP)
                            .multiply(BigDecimal.valueOf(100));
                    dto.setProfitLossPercentage(profitLossPercentage);
                }
            } else {
                log.warn("Product not found or net value is null for fund code: {}", asset.getFundCode());
            }
            return dto;
        }).collect(Collectors.toList());
    }

    @Override
    @Transactional
    public void updateAssetFromOrder(com.mm.fund.common.entity.FundOrder fundOrder) {
        int transactionTypeCode = fundOrder.getTransactionType();

        if (transactionTypeCode == TransactionType.SELL.getCode()) { // SELL order
            // For SELL orders, we would reduce the shares
            UserAsset existingAsset = userAssetMapper.findByUserIdAndFundCode(fundOrder.getUserId(),
                    fundOrder.getFundCode());
            if (existingAsset != null) {
                BigDecimal sharesToSell = fundOrder.getShares();
                BigDecimal costOfSoldShares = sharesToSell.multiply(existingAsset.getAverageCost());

                BigDecimal newTotalShares = existingAsset.getTotalShares().subtract(sharesToSell);
                BigDecimal newTotalCost = existingAsset.getTotalCost().subtract(costOfSoldShares);

                if (newTotalShares.compareTo(BigDecimal.ZERO) <= 0) {
                    // Remove the asset if no shares left
                    userAssetMapper.delete(existingAsset.getId());
                } else {
                    existingAsset.setTotalShares(newTotalShares);
                    existingAsset.setTotalCost(newTotalCost);
                    // Average cost remains the same for SELL
                    userAssetMapper.update(existingAsset);
                }
            }
        } else if (transactionTypeCode == TransactionType.BUY.getCode()) { // BUY order
            UserAsset existingAsset = userAssetMapper.findByUserIdAndFundCode(fundOrder.getUserId(),
                    fundOrder.getFundCode());

            if (existingAsset != null) {
                // Update existing asset
                BigDecimal newTotalShares = existingAsset.getTotalShares().add(fundOrder.getShares());
                BigDecimal newTotalCost = existingAsset.getTotalCost().add(fundOrder.getConfirmedAmount());
                BigDecimal newAverageCost = newTotalCost.divide(newTotalShares, 4, RoundingMode.HALF_UP);

                existingAsset.setTotalShares(newTotalShares);
                existingAsset.setTotalCost(newTotalCost);
                existingAsset.setAverageCost(newAverageCost);
                userAssetMapper.update(existingAsset);
            } else {
                // Create new asset
                UserAsset newAsset = new UserAsset();
                newAsset.setUserId(fundOrder.getUserId());
                newAsset.setFundCode(fundOrder.getFundCode());
                newAsset.setTotalShares(fundOrder.getShares());
                newAsset.setTotalCost(fundOrder.getConfirmedAmount());
                // Calculate average cost based on total shares and total cost
                if (fundOrder.getShares().compareTo(BigDecimal.ZERO) > 0) {
                    BigDecimal averageCost = fundOrder.getConfirmedAmount().divide(fundOrder.getShares(), 4,
                            RoundingMode.HALF_UP);
                    newAsset.setAverageCost(averageCost);
                } else {
                    newAsset.setAverageCost(BigDecimal.ZERO);
                }
                userAssetMapper.insert(newAsset);
            }
        }
    }

    @Override
    public UserTotalAssetDto getUserTotalAsset(Long userId) {
        List<UserAsset> userAssets = userAssetMapper.findByUserId(userId);

        UserTotalAssetDto totalAssetDto = new UserTotalAssetDto();
        totalAssetDto.setUserId(userId);

        BigDecimal totalAssets = BigDecimal.ZERO; // Total assets
        BigDecimal totalCost = BigDecimal.ZERO; // Total cost
        BigDecimal totalProfitLoss = BigDecimal.ZERO; // Total profit/loss
        int fundCount = userAssets.size(); // Number of funds held

        for (UserAsset asset : userAssets) {
            // Get current net value
            FundProduct product = productFeignClient.getProductByCode(asset.getFundCode());

            if (product != null && product.getNetValue() != null) {
                BigDecimal currentNetValue = product.getNetValue();
                BigDecimal currentValue = asset.getTotalShares().multiply(currentNetValue);
                BigDecimal profitLoss = currentValue.subtract(asset.getTotalCost());

                // Accumulate calculations
                totalAssets = totalAssets.add(currentValue);
                totalCost = totalCost.add(asset.getTotalCost());
                totalProfitLoss = totalProfitLoss.add(profitLoss);
            } else {
                log.warn("Product not found or net value is null for fund code: {}", asset.getFundCode());
            }
        }

        // Set calculation results
        totalAssetDto.setTotalAssets(totalAssets);
        totalAssetDto.setTotalCost(totalCost);
        totalAssetDto.setTotalProfitLoss(totalProfitLoss);
        totalAssetDto.setFundCount(fundCount);

        // Calculate profit/loss percentage
        if (totalCost.compareTo(BigDecimal.ZERO) != 0) {
            BigDecimal profitLossPercentage = totalProfitLoss
                    .divide(totalCost, 4, RoundingMode.HALF_UP)
                    .multiply(BigDecimal.valueOf(100));
            totalAssetDto.setProfitLossPercentage(profitLossPercentage);
        } else {
            totalAssetDto.setProfitLossPercentage(BigDecimal.ZERO);
        }

        return totalAssetDto;
    }
}
