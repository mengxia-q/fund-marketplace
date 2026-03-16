package com.mm.fund.asset.batch;

import com.mm.fund.asset.client.ProductFeignClient;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.common.entity.UserAsset;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.item.ItemProcessor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.math.RoundingMode;

@Component
public class UserAssetPnlProcessor implements ItemProcessor<UserAsset, UserAsset> {

    private static final Logger logger = LoggerFactory.getLogger(UserAssetPnlProcessor.class);

    @Autowired
    private ProductFeignClient productFeignClient;

    @Override
    public UserAsset process(UserAsset asset) throws Exception {
        logger.debug("Processing user asset: {}", asset.getId());
        // Get latest product info
        FundProduct product = productFeignClient.getProductByCode(asset.getFundCode());

        if (product != null && product.getNetValue() != null) {
            BigDecimal currentNetValue = product.getNetValue();
            BigDecimal currentValue = asset.getTotalShares().multiply(currentNetValue);
            BigDecimal totalProfitLoss = currentValue.subtract(asset.getTotalCost());

            asset.setCurrentValue(currentValue);
            asset.setTotalProfitLoss(totalProfitLoss);

            if (asset.getTotalCost().compareTo(BigDecimal.ZERO) > 0) {
                BigDecimal profitLossPercentage = totalProfitLoss
                        .divide(asset.getTotalCost(), 4, RoundingMode.HALF_UP)
                        .multiply(BigDecimal.valueOf(100));
                asset.setProfitLossPercentage(profitLossPercentage);
            }
            logger.debug("Finished processing user asset: {} with PnL: {}", asset.getId(), asset.getTotalProfitLoss());
            return asset;
        }
        logger.warn("Skipping user asset {} due to missing product info for fund code {}", asset.getId(), asset.getFundCode());
        // If product info is not found, we skip this asset by returning null
        return null;
    }
}
