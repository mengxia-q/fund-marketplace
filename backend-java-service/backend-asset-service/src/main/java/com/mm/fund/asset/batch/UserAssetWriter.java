package com.mm.fund.asset.batch;

import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.common.entity.UserAsset;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.item.Chunk;
import org.springframework.batch.item.ItemWriter;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

@Component
public class UserAssetWriter implements ItemWriter<UserAsset> {

    private static final Logger logger = LoggerFactory.getLogger(UserAssetWriter.class);

    @Autowired
    private UserAssetMapper userAssetMapper;

    @Override
    public void write(Chunk<? extends UserAsset> chunk) throws Exception {
        logger.debug("Writing chunk of {} user assets", chunk.size());
        // In a real high-performance scenario, a batch update method in the mapper would be better.
        // To get the list of items, you call chunk.getItems()
        for (UserAsset asset : chunk.getItems()) {
            userAssetMapper.update(asset);
            logger.debug("Updated user asset: {}", asset.getId());
        }
        logger.debug("Finished writing chunk of {} user assets", chunk.size());
    }
}