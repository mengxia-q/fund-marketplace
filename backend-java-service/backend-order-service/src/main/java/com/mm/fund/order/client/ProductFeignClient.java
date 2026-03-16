package com.mm.fund.order.client;

import com.mm.fund.common.entity.FundProduct;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

@FeignClient(name = "backend-product-service")
public interface ProductFeignClient {
    
    @GetMapping("/public/product/code/{fundCode}")
    FundProduct getProductByCode(@PathVariable("fundCode") String fundCode);
}