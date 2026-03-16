package com.mm.fund.asset.controller;

import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.dto.UserTotalAssetDto;
import com.mm.fund.asset.service.UserAssetService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.ResponseEntity;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserAssetControllerTest {

    @Mock
    private UserAssetService userAssetService;

    @InjectMocks
    private UserAssetController userAssetController;

    @Test
    void testGetUserHoldings() {
        // Given
        UserAssetDetailDto assetDetail = new UserAssetDetailDto();
        assetDetail.setFundCode("FUND001");
        List<UserAssetDetailDto> expectedAssets = Arrays.asList(assetDetail);
        when(userAssetService.getUserAssetsWithPnl(100L)).thenReturn(expectedAssets);

        // When
        List<UserAssetDetailDto> result = userAssetController.getUserHoldings(100L);

        // Then
        assertEquals(1, result.size());
        assertEquals("FUND001", result.get(0).getFundCode());
        verify(userAssetService).getUserAssetsWithPnl(100L);
    }

    @Test
    void testGetUserTotalAsset() {
        // Given
        UserTotalAssetDto totalAsset = new UserTotalAssetDto();
        totalAsset.setTotalAssets(new BigDecimal("10000.00"));
        totalAsset.setUserId(100L);
        when(userAssetService.getUserTotalAsset(100L)).thenReturn(totalAsset);

        // When
        UserTotalAssetDto result = userAssetController.getUserTotalAsset(100L);

        // Then
        assertEquals(new BigDecimal("10000.00"), result.getTotalAssets());
        assertEquals(100L, result.getUserId());
        verify(userAssetService).getUserTotalAsset(100L);
    }
}