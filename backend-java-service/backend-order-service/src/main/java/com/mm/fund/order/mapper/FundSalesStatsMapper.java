package com.mm.fund.order.mapper;

import com.mm.fund.common.entity.FundSalesStats;
import org.apache.ibatis.annotations.Mapper;

@Mapper
public interface FundSalesStatsMapper {
    void insert(FundSalesStats stats);
}
