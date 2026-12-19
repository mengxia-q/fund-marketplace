package com.mm.fund.mcp.client;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

/** Calls the asset service's internal endpoint; FeignConfig adds the internal service token. */
@FeignClient(name = "backend-asset-service")
public interface AssetClient {
    @GetMapping("/internal/asset/holdings/{userId}")
    Object getUserAssets(@PathVariable("userId") Long userId);
}
