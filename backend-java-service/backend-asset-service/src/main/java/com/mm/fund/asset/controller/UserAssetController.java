package com.mm.fund.asset.controller;

import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.dto.UserTotalAssetDto;
import com.mm.fund.asset.service.UserAssetService;
import com.mm.fund.util.JwtUtil;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * The logged-in user's own assets. The user id comes from the verified access token,
 * never from the request path, so one user cannot read another user's holdings.
 */
@RestController
@RequestMapping("/asset")
public class UserAssetController {

    private final UserAssetService userAssetService;
    private final JwtUtil jwtUtil;

    public UserAssetController(UserAssetService userAssetService, JwtUtil jwtUtil) {
        this.userAssetService = userAssetService;
        this.jwtUtil = jwtUtil;
    }

    @GetMapping("/holdings")
    public List<UserAssetDetailDto> getMyHoldings(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return userAssetService.getUserAssetsWithPnl(currentUserId(authorization));
    }

    @GetMapping("/total")
    public UserTotalAssetDto getMyTotalAsset(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return userAssetService.getUserTotalAsset(currentUserId(authorization));
    }

    private Long currentUserId(String authorization) {
        // The security filter has already verified the token; this only reads its userId claim.
        Long userId = authorization.startsWith("Bearer ") ? jwtUtil.extractUserId(authorization.substring(7)) : null;
        if (userId == null) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Token has no user id");
        }
        return userId;
    }
}
