package com.mm.fund.product.service;

import com.mm.fund.common.entity.FundNetValueHistory;

import java.util.List;

public interface FundNetValueHistoryService {

    void save(FundNetValueHistory history);

    List<FundNetValueHistory> findByFundCode(String fundCode);
}
