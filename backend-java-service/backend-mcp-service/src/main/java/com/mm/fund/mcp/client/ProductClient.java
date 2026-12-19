package com.mm.fund.mcp.client;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

@FeignClient(name = "backend-product-service")
public interface ProductClient {
    @GetMapping("/public/product/list")
    Object getFundList();

    @GetMapping("/public/product/code/{fundCode}")
    Object getFundDetail(@PathVariable("fundCode") String fundCode);

    @GetMapping("/public/market/indices/{code}")
    Object getIndexSummary(@PathVariable("code") String code);
}
