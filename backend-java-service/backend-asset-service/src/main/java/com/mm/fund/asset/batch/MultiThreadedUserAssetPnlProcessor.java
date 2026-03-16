package com.mm.fund.asset.batch;

import com.mm.fund.asset.client.ProductFeignClient;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.common.entity.UserAsset;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.core.StepExecution;
import org.springframework.batch.core.annotation.BeforeStep;
import org.springframework.batch.item.ItemProcessor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.core.task.TaskExecutor;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Consumer;

/**
 * Multi-threaded processor for user asset PnL calculation
 * This processor uses a thread pool to process multiple assets concurrently
 * while ensuring thread safety by using immutable objects and atomic operations
 * This processor is designed to work with BatchedUserAssetReader that provides batches of UserAsset
 */
@Component
public class MultiThreadedUserAssetPnlProcessor implements ItemProcessor<List<UserAsset>, List<UserAsset>> {

    private static final Logger logger = LoggerFactory.getLogger(MultiThreadedUserAssetPnlProcessor.class);

    @Autowired
    private ProductFeignClient productFeignClient;

    @Autowired
    @Qualifier("batchTaskExecutor")
    private TaskExecutor taskExecutor;

    private StepExecution stepExecution;

    @BeforeStep
    public void beforeStep(StepExecution stepExecution) {
        this.stepExecution = stepExecution;
    }

    @Override
    public List<UserAsset> process(List<UserAsset> userAssets) throws Exception {
        if (userAssets == null || userAssets.isEmpty()) {
            return null;
        }

        logger.info("Processing {} user assets concurrently", userAssets.size());

        // Create a list to hold CompletableFuture for each asset processing
        List<CompletableFuture<UserAsset>> futures = new ArrayList<>();

        for (UserAsset asset : userAssets) {
            CompletableFuture<UserAsset> future = CompletableFuture.supplyAsync(() -> {
                try {
                    logger.debug("Processing user asset: {} in thread: {}", asset.getId(), Thread.currentThread().getName());
                    return processSingleAsset(asset);
                } catch (Exception e) {
                    logger.error("Error processing user asset: {}", asset.getId(), e);
                    // Return null to skip this asset, similar to the original processor
                    return null;
                }
            }, taskExecutor);

            futures.add(future);
        }

        // Wait for all futures to complete and collect results
        List<UserAsset> results = new ArrayList<>();
        for (CompletableFuture<UserAsset> future : futures) {
            UserAsset processedAsset = future.get(); // This will block until the future completes
            if (processedAsset != null) {
                results.add(processedAsset);
            }
        }

        logger.info("Finished processing {} user assets, {} successfully processed", userAssets.size(), results.size());
        return results;
    }

    /**
     * Process a single user asset - this is the original processing logic
     * extracted to be used in the multi-threaded context
     */
    private UserAsset processSingleAsset(UserAsset asset) throws Exception {
        // Get latest product info
        FundProduct product = productFeignClient.getProductByCode(asset.getFundCode());

        if (product != null && product.getNetValue() != null) {
            BigDecimal currentNetValue = product.getNetValue();
            BigDecimal currentValue = asset.getTotalShares().multiply(currentNetValue);
            BigDecimal totalProfitLoss = currentValue.subtract(asset.getTotalCost());

            // Create a new instance to avoid thread safety issues
            UserAsset updatedAsset = new UserAsset();
            updatedAsset.setId(asset.getId());
            updatedAsset.setUserId(asset.getUserId());
            updatedAsset.setFundCode(asset.getFundCode());
            updatedAsset.setTotalShares(asset.getTotalShares());
            updatedAsset.setAverageCost(asset.getAverageCost());
            updatedAsset.setTotalCost(asset.getTotalCost());
            updatedAsset.setCurrentValue(currentValue);
            updatedAsset.setTotalProfitLoss(totalProfitLoss);

            if (asset.getTotalCost().compareTo(BigDecimal.ZERO) > 0) {
                BigDecimal profitLossPercentage = totalProfitLoss
                        .divide(asset.getTotalCost(), 4, RoundingMode.HALF_UP)
                        .multiply(BigDecimal.valueOf(100));
                updatedAsset.setProfitLossPercentage(profitLossPercentage);
            } else {
                updatedAsset.setProfitLossPercentage(BigDecimal.ZERO);
            }

            updatedAsset.setCreateTime(asset.getCreateTime());
            updatedAsset.setUpdateTime(asset.getUpdateTime());

            logger.debug("Finished processing user asset: {} with PnL: {}", asset.getId(), updatedAsset.getTotalProfitLoss());
            return updatedAsset;
        }

        logger.warn("Skipping user asset {} due to missing product info for fund code {}", asset.getId(), asset.getFundCode());
        // If product info is not found, we skip this asset by returning null
        return null;
    }
}