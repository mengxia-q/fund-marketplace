package com.mm.fund.asset.controller;

import com.mm.fund.asset.dto.UserAssetDetailDto;
import com.mm.fund.asset.service.UserAssetService;
import com.mm.fund.util.InternalServiceToken;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * Service-to-service endpoint used by the MCP server. Not routed by the gateway (it denies /internal/**)
 * and rejected unless the caller presents the shared internal service token.
 */
@RestController
@RequestMapping("/internal/asset")
public class InternalAssetController {

    private final UserAssetService userAssetService;
    private final String internalToken;

    public InternalAssetController(UserAssetService userAssetService,
                                   @Value("${internal.service-token:}") String internalToken) {
        this.userAssetService = userAssetService;
        this.internalToken = internalToken;
    }

    @GetMapping("/holdings/{userId}")
    public List<UserAssetDetailDto> getUserHoldings(
            @PathVariable("userId") Long userId,
            @RequestHeader(value = InternalServiceToken.HEADER, required = false) String token) {
        if (!InternalServiceToken.matches(internalToken, token)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        return userAssetService.getUserAssetsWithPnl(userId);
    }
}
