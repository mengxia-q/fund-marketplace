package com.mm.fund.asset.service;

import com.mm.fund.asset.client.ProductFeignClient;
import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.dto.UserTotalAssetDto;
import com.mm.fund.asset.mapper.UserAssetMapper;
import com.mm.fund.asset.service.impl.UserAssetServiceImpl;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.common.entity.UserAsset;
import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.common.constant.TransactionType;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.RedisTemplate;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserAssetServiceTest {

    @Mock
    private UserAssetMapper userAssetMapper;

    @Mock
    private ProductFeignClient productFeignClient;

    @Mock
    private RedisTemplate<String, Object> redisTemplate;

    @InjectMocks
    private UserAssetServiceImpl userAssetService;

    private UserAsset userAsset;
    private FundProduct fundProduct;

    @BeforeEach
    void setUp() {
        userAsset = new UserAsset();
        userAsset.setId(1L);
        userAsset.setUserId(100L);
        userAsset.setFundCode("FUND001");
        userAsset.setTotalShares(new BigDecimal("100.00"));
        userAsset.setTotalCost(new BigDecimal("5000.00"));
        userAsset.setAverageCost(new BigDecimal("50.00"));

        fundProduct = new FundProduct();
        fundProduct.setCode("FUND001");
        fundProduct.setName("FUND001");
        fundProduct.setNetValue(new BigDecimal("55.00"));
    }

    @Test
    void testGetUserAssetsWithPnl() {
        // Given
        List<UserAsset> userAssets = Arrays.asList(userAsset);
        when(userAssetMapper.findByUserId(100L)).thenReturn(userAssets);
        when(productFeignClient.getProductByCode("FUND001")).thenReturn(fundProduct);

        // When
        List<UserAssetDetailDto> result = userAssetService.getUserAssetsWithPnl(100L);

        // Then
        assertEquals(1, result.size());
        UserAssetDetailDto dto = result.get(0);
        assertEquals("FUND001", dto.getFundCode());
        assertEquals(0, dto.getCurrentValue().compareTo(new BigDecimal("5500.00")), "Current value should match"); // 100 * 55
        assertEquals(0, dto.getTotalProfitLoss().compareTo(new BigDecimal("500.00")), "Total profit/loss should match"); // 5500 - 5000
        assertEquals("FUND001", dto.getFundName());
        assertEquals(0, dto.getCurrentNetValue().compareTo(new BigDecimal("55.00")), "Current net value should match");
        
        verify(userAssetMapper).findByUserId(100L);
        verify(productFeignClient).getProductByCode("FUND001");
    }

    @Test
    void testUpdateAssetFromOrder_Buy() {
        // Given
        FundOrder fundOrder = new FundOrder();
        fundOrder.setUserId(100L);
        fundOrder.setFundCode("FUND001");
        fundOrder.setTransactionType(TransactionType.BUY.getCode());
        fundOrder.setAmount(new BigDecimal("1000.00"));
        fundOrder.setShares(new BigDecimal("20.0000"));
        fundOrder.setConfirmedAmount(new BigDecimal("1000.00"));

        when(userAssetMapper.findByUserIdAndFundCode(100L, "FUND001")).thenReturn(userAsset);

        // When
        userAssetService.updateAssetFromOrder(fundOrder);

        // Then
        verify(userAssetMapper).update(any(UserAsset.class));
    }

    @Test
    void testUpdateAssetFromOrder_BuyNewAsset() {
        // Given
        FundOrder fundOrder = new FundOrder();
        fundOrder.setUserId(100L);
        fundOrder.setFundCode("FUND002");
        fundOrder.setTransactionType(TransactionType.BUY.getCode());
        fundOrder.setAmount(new BigDecimal("1000.00"));
        fundOrder.setShares(new BigDecimal("20.0000"));
        fundOrder.setConfirmedAmount(new BigDecimal("1000.00"));

        when(userAssetMapper.findByUserIdAndFundCode(100L, "FUND002")).thenReturn(null);

        // When
        userAssetService.updateAssetFromOrder(fundOrder);

        // Then
        verify(userAssetMapper).insert(any(UserAsset.class));
    }

    @Test
    void testUpdateAssetFromOrder_Sell() {
        // Given
        FundOrder fundOrder = new FundOrder();
        fundOrder.setUserId(100L);
        fundOrder.setFundCode("FUND001");
        fundOrder.setTransactionType(TransactionType.SELL.getCode());
        fundOrder.setAmount(new BigDecimal("1000.00"));
        fundOrder.setShares(new BigDecimal("10.0000"));
        fundOrder.setConfirmedAmount(new BigDecimal("1000.00"));

        when(userAssetMapper.findByUserIdAndFundCode(100L, "FUND001")).thenReturn(userAsset);

        // When
        userAssetService.updateAssetFromOrder(fundOrder);

        // Then
        verify(userAssetMapper).update(any(UserAsset.class));
    }

    @Test
    void testGetUserTotalAsset() {
        // Given
        List<UserAsset> userAssets = Arrays.asList(userAsset);
        when(userAssetMapper.findByUserId(100L)).thenReturn(userAssets);
        when(productFeignClient.getProductByCode("FUND001")).thenReturn(fundProduct);

        // When
        UserTotalAssetDto result = userAssetService.getUserTotalAsset(100L);

        // Then
        assertNotNull(result);
        assertEquals(100L, result.getUserId());
        assertEquals(0, result.getTotalAssets().compareTo(new BigDecimal("5500.00")), "Total assets should match");
        assertEquals(0, result.getTotalCost().compareTo(new BigDecimal("5000.00")), "Total cost should match");
        assertEquals(0, result.getTotalProfitLoss().compareTo(new BigDecimal("500.00")), "Total profit/loss should match");
        assertEquals(Integer.valueOf(1), result.getFundCount());
        
        verify(userAssetMapper).findByUserId(100L);
        verify(productFeignClient).getProductByCode("FUND001");
    }
}