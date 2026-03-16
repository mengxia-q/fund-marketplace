package com.mm.fund.asset.batch;

import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.common.entity.UserAsset;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.core.StepExecution;
import org.springframework.batch.core.annotation.BeforeStep;
import org.springframework.batch.item.ItemReader;

import java.util.List;

public class UserAssetPartitionReader implements ItemReader<UserAsset> {

    private static final Logger logger = LoggerFactory.getLogger(UserAssetPartitionReader.class);

    private final UserAssetMapper userAssetMapper;
    private List<UserAsset> userAssets;
    private int nextAssetIndex;
    private final long minId;
    private final long maxId;

    public UserAssetPartitionReader(
            UserAssetMapper userAssetMapper,
            long minId,
            long maxId) {
        this.userAssetMapper = userAssetMapper;
        this.minId = minId;
        this.maxId = maxId;
        this.nextAssetIndex = 0;
        logger.info("UserAssetPartitionReader initialized for minId: {} and maxId: {}", minId, maxId);
    }

    @BeforeStep
    public void beforeStep(StepExecution stepExecution) {
        logger.info("Loading user assets for partition [minId: {}, maxId: {}]", minId, maxId);
        // Load the data for the partition before the step starts
        userAssets = userAssetMapper.findAssetsByPartition(minId, maxId);
        logger.info("Loaded {} user assets for partition [minId: {}, maxId: {}]", userAssets.size(), minId, maxId);
    }

    @Override
    public UserAsset read() {
        UserAsset nextAsset = null;
        if (nextAssetIndex < userAssets.size()) {
            nextAsset = userAssets.get(nextAssetIndex);
            nextAssetIndex++;
            logger.debug("Reading user asset: {}", nextAsset.getId());
        }
        return nextAsset;
    }
}
