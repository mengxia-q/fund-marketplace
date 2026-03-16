package com.mm.fund.asset.batch;

import com.mm.fund.asset.mapper.UserAssetMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.core.partition.support.Partitioner;
import org.springframework.batch.item.ExecutionContext;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

@Component
public class UserAssetPartitioner implements Partitioner {

    private static final Logger logger = LoggerFactory.getLogger(UserAssetPartitioner.class);

    @Autowired
    private UserAssetMapper userAssetMapper;

    @Override
    public Map<String, ExecutionContext> partition(int gridSize) {
        logger.info("Starting partitioning with gridSize: {}", gridSize);
        Long min = userAssetMapper.findMinId();
        Long max = userAssetMapper.findMaxId();

        if (min == null || max == null) {
            logger.warn("No data found for partitioning. minId: {}, maxId: {}", min, max);
            // No data to process
            return new HashMap<>();
        }

        long targetSize = (max - min) / gridSize + 1;

        Map<String, ExecutionContext> result = new HashMap<>();
        long number = 0;
        long start = min;
        long end = start + targetSize - 1;

        while (start <= max) {
            ExecutionContext value = new ExecutionContext();
            String partitionName = "partition" + number;
            result.put(partitionName, value);

            if (end >= max) {
                end = max;
            }
            value.putLong("minId", start);
            value.putLong("maxId", end);

            logger.info("Created partition {}: minId={}, maxId={}", partitionName, start, end);

            start += targetSize;
            end += targetSize;
            number++;
        }
        logger.info("Finished partitioning. Created {} partitions.", number);
        return result;
    }
}
