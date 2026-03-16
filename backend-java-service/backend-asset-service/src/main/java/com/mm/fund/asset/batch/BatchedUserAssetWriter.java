package com.mm.fund.asset.batch;

import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.common.entity.UserAsset;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.item.Chunk;
import org.springframework.batch.item.ItemWriter;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * Writer for batched user assets
 * This writer handles lists of user assets that have been processed in batches
 */
@Component
public class BatchedUserAssetWriter implements ItemWriter<List<UserAsset>> {

    private static final Logger logger = LoggerFactory.getLogger(BatchedUserAssetWriter.class);

    @Autowired
    private UserAssetMapper userAssetMapper;

    @Override
    public void write(Chunk<? extends List<UserAsset>> chunk) throws Exception {
        int totalAssets = 0;
        
        logger.debug("Writing chunk of {} asset batches", chunk.size());
        
        for (List<UserAsset> assetBatch : chunk.getItems()) {
            if (assetBatch != null && !assetBatch.isEmpty()) {
                // Process each batch of assets
                for (UserAsset asset : assetBatch) {
                    if (asset != null) {
                        userAssetMapper.update(asset);
                        logger.debug("Updated user asset: {}", asset.getId());
                        totalAssets++;
                    }
                }
            }
        }
        
        logger.debug("Finished writing chunk of {} asset batches, total assets updated: {}", chunk.size(), totalAssets);
    }
}