package com.mm.fund.mcp.client;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

@FeignClient(name = "backend-asset-service")
public interface AssetClient {
    @GetMapping("/public/asset/holdings/{userId}")
    Object getUserAssets(@PathVariable("userId") Long userId);
}
