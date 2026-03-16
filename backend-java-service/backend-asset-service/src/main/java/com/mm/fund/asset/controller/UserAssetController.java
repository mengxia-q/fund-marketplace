package com.mm.fund.asset.controller;

import com.mm.fund.asset.dto.UserTotalAssetDto;
import com.mm.fund.asset.service.UserAssetService;
import com.mm.fund.common.entity.UserAsset;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/public/asset")
public class UserAssetController {

    @Autowired
    private UserAssetService userAssetService;

    @GetMapping("/holdings/{userId}")
    public List<com.mm.fund.asset.dto.UserAssetDetailDto> getUserHoldings(@PathVariable("userId") Long userId) {
        return userAssetService.getUserAssetsWithPnl(userId);
    }

    @GetMapping("/total/{userId}")
    public UserTotalAssetDto getUserTotalAsset(@PathVariable("userId") Long userId) {
        return userAssetService.getUserTotalAsset(userId);
    }
}
