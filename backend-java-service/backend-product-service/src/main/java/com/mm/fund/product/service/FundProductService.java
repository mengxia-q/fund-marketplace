package com.mm.fund.product.service;

import com.mm.fund.common.entity.FundProduct;

import java.util.List;

public interface FundProductService {

    FundProduct findById(String id);

    List<FundProduct> findAll();

    FundProduct findByCode(String code);

    FundProduct addProduct(FundProduct fundProduct);

    FundProduct updateProduct(FundProduct fundProduct);

    void updateNetValues();
}
