package com.mm.fund.product.service.impl;

import com.mm.fund.common.entity.FundNetValueHistory;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.product.repository.FundProductRepository;
import com.mm.fund.product.service.FundNetValueHistoryService;
import com.mm.fund.product.service.FundProductService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

@Service
public class FundProductServiceImpl implements FundProductService {

    @Autowired
    private FundProductRepository fundProductRepository;

    @Autowired
    private RedisTemplate<String, Object> redisTemplate;

    @Autowired
    private FundNetValueHistoryService fundNetValueHistoryService;

    private final Random random = new Random();

    public static final String KEY_PREFIX_PRODUCT = "fund:product:id:";
    public static final String KEY_ALL_PRODUCTS = "fund:product:all";
    private static final long CACHE_NULL_TTL = 5; // In minutes

    @Override
    public FundProduct findById(String id) {
        String key = KEY_PREFIX_PRODUCT + id;

        // 1. Try to get from cache
        Object cachedObject = redisTemplate.opsForValue().get(key);
        if (cachedObject != null) {
            // Check for null placeholder
            if (cachedObject instanceof String && cachedObject.equals("NULL")) {
                return null;
            }
            return (FundProduct) cachedObject;
        }

        // 2. Get from DB if not in cache
        FundProduct fundProduct = fundProductRepository.findById(id).orElse(null);

        // 3. Put into cache
        if (fundProduct != null) {
            redisTemplate.opsForValue().set(key, fundProduct, 24, TimeUnit.HOURS);
        } else {
            // Cache a null placeholder to prevent cache penetration
            redisTemplate.opsForValue().set(key, "NULL", CACHE_NULL_TTL, TimeUnit.MINUTES);
        }

        return fundProduct;
    }

    @Override
    public List<FundProduct> findAll() {
        // 1. Try to get from cache
        Object cachedObject = redisTemplate.opsForValue().get(KEY_ALL_PRODUCTS);
        if (cachedObject != null) {
            return (List<FundProduct>) cachedObject;
        }

        // 2. Get from DB
        List<FundProduct> allProducts = fundProductRepository.findAll();

        // 3. Put into cache
        if (allProducts != null && !allProducts.isEmpty()) {
            redisTemplate.opsForValue().set(KEY_ALL_PRODUCTS, allProducts, 1, TimeUnit.HOURS);
        }

        return allProducts;
    }

    @Override
    public FundProduct findByCode(String code) {
        // This method is not cached as it is used for internal calls where performance is less critical
        return fundProductRepository.findByCode(code).orElse(null);
    }

    @Override
    public FundProduct addProduct(FundProduct fundProduct) {
        fundProduct.setId(UUID.randomUUID().toString());
        fundProduct.setCreateTime(LocalDateTime.now());
        fundProduct.setUpdateTime(LocalDateTime.now());
        fundProductRepository.save(fundProduct);
        // Invalidate cache
        redisTemplate.delete(KEY_ALL_PRODUCTS);
        return fundProduct;
    }

    @Override
    public FundProduct updateProduct(FundProduct fundProduct) {
        fundProduct.setUpdateTime(LocalDateTime.now());
        fundProductRepository.save(fundProduct);
        // Invalidate caches
        redisTemplate.delete(KEY_ALL_PRODUCTS);
        redisTemplate.delete(KEY_PREFIX_PRODUCT + fundProduct.getId());
        return fundProductRepository.findById(fundProduct.getId()).orElse(null);
    }

    private static final Logger logger = LoggerFactory.getLogger(FundProductServiceImpl.class);

    @Override
    public void updateNetValues() {
        logger.info("Starting updateNetValues task");
        List<FundProduct> products = this.findAll();

        for (FundProduct product : products) {
            // 1. Simulate generating a new net value
            BigDecimal oldNetValue = product.getNetValue() != null ? product.getNetValue() : BigDecimal.ONE;
            // Fluctuate between -5% and +5%
            double fluctuation = (random.nextDouble() * 0.10) - 0.05;
            BigDecimal newNetValue = oldNetValue.multiply(BigDecimal.ONE.add(BigDecimal.valueOf(fluctuation)))
                    .setScale(4, RoundingMode.HALF_UP);

            // 2. Update the product's current net value
            product.setNetValue(newNetValue);
            this.updateProduct(product);

            // 3. Save the new value to history
            FundNetValueHistory history = new FundNetValueHistory();
            history.setFundCode(product.getCode());
            history.setNetValue(newNetValue);
            history.setValueDate(LocalDate.now());
            fundNetValueHistoryService.save(history);
        }
        logger.info("Finished updateNetValues task");
    }
}
