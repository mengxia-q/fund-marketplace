package com.mm.fund.asset.service;

import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.dto.UserTotalAssetDto;

import java.util.List;

public interface UserAssetService {

    List<UserAssetDetailDto> getUserAssetsWithPnl(Long userId);

    void updateAssetFromOrder(com.mm.fund.common.entity.FundOrder fundOrder);

    /**
     * Get user asset summary information
     * 
     * @param userId User ID
     * @return User asset summary information
     */
    UserTotalAssetDto getUserTotalAsset(Long userId);

    // The logic for updating assets based on orders will be added later
}
