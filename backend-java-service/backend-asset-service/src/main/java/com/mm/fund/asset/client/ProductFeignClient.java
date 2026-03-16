package com.mm.fund.asset.client;

import com.mm.fund.common.entity.FundProduct;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

@FeignClient("backend-product-service")
public interface ProductFeignClient {

    // Assuming fundCode is unique and there is an endpoint to get product by code
    // I will need to add this endpoint to fund-product-service
    @GetMapping("/public/product/code/{fundCode}")
    FundProduct getProductByCode(@PathVariable("fundCode") String fundCode);
}
