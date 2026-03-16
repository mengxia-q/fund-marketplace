package com.mm.fund.asset.batch;

import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.common.entity.UserAsset;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.core.StepExecution;
import org.springframework.batch.core.annotation.BeforeStep;
import org.springframework.batch.item.ItemReader;

import java.util.List;

/**
 * A batched reader that reads user assets in larger chunks for multi-threaded processing
 * This reader collects multiple individual assets into batches for more efficient multi-threading
 */
public class BatchedUserAssetReader implements ItemReader<List<UserAsset>> {

    private static final Logger logger = LoggerFactory.getLogger(BatchedUserAssetReader.class);

    private final UserAssetMapper userAssetMapper;
    private List<UserAsset> allUserAssets;
    private int currentIndex;
    private final long minId;
    private final long maxId;
    private final int batchSize; // Number of assets to return in each batch

    public BatchedUserAssetReader(UserAssetMapper userAssetMapper, long minId, long maxId, int batchSize) {
        this.userAssetMapper = userAssetMapper;
        this.minId = minId;
        this.maxId = maxId;
        this.batchSize = batchSize;
        this.currentIndex = 0;
        logger.info("BatchedUserAssetReader initialized for minId: {}, maxId: {}, batch size: {}", minId, maxId, batchSize);
    }

    @BeforeStep
    public void beforeStep(StepExecution stepExecution) {
        logger.info("Loading user assets for partition [minId: {}, maxId: {}]", minId, maxId);
        // Load the data for the partition before the step starts
        allUserAssets = userAssetMapper.findAssetsByPartition(minId, maxId);
        currentIndex = 0;
        logger.info("Loaded {} user assets for partition [minId: {}, maxId: {}]", allUserAssets.size(), minId, maxId);
    }

    @Override
    public List<UserAsset> read() {
        if (allUserAssets == null || currentIndex >= allUserAssets.size()) {
            // No more assets to process
            return null;
        }

        // Calculate the end index for this batch
        int endIndex = Math.min(currentIndex + batchSize, allUserAssets.size());
        
        // Extract the batch
        java.util.List<UserAsset> batch = allUserAssets.subList(currentIndex, endIndex);
        
        logger.debug("Reading batch of {} user assets starting from index {}", batch.size(), currentIndex);
        
        // Update the current index for the next read
        currentIndex = endIndex;
        
        return batch;
    }
}