package com.mm.fund.asset.controller;

import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.dto.UserTotalAssetDto;
import com.mm.fund.asset.service.UserAssetService;
import com.mm.fund.util.JwtUtil;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.web.server.ResponseStatusException;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserAssetControllerTest {

    @Mock
    private UserAssetService userAssetService;

    @Mock
    private JwtUtil jwtUtil;

    @InjectMocks
    private UserAssetController userAssetController;

    @Test
    void holdingsUseTheUserIdFromTheToken() {
        UserAssetDetailDto assetDetail = new UserAssetDetailDto();
        assetDetail.setFundCode("FUND001");
        when(jwtUtil.extractUserId("tok")).thenReturn(100L);
        when(userAssetService.getUserAssetsWithPnl(100L)).thenReturn(List.of(assetDetail));

        List<UserAssetDetailDto> result = userAssetController.getMyHoldings("Bearer tok");

        assertEquals(1, result.size());
        assertEquals("FUND001", result.get(0).getFundCode());
        verify(userAssetService).getUserAssetsWithPnl(100L);
    }

    @Test
    void totalUsesTheUserIdFromTheToken() {
        UserTotalAssetDto totalAsset = new UserTotalAssetDto();
        totalAsset.setTotalAssets(new BigDecimal("10000.00"));
        totalAsset.setUserId(100L);
        when(jwtUtil.extractUserId("tok")).thenReturn(100L);
        when(userAssetService.getUserTotalAsset(100L)).thenReturn(totalAsset);

        UserTotalAssetDto result = userAssetController.getMyTotalAsset("Bearer tok");

        assertEquals(new BigDecimal("10000.00"), result.getTotalAssets());
        verify(userAssetService).getUserTotalAsset(100L);
    }

    @Test
    void tokenWithoutUserIdIsRejected() {
        when(jwtUtil.extractUserId("admintok")).thenReturn(null);

        assertThrows(ResponseStatusException.class, () -> userAssetController.getMyHoldings("Bearer admintok"));
        verifyNoInteractions(userAssetService);
    }
}
