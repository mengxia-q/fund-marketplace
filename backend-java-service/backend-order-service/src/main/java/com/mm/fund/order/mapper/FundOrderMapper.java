package com.mm.fund.order.mapper;

import com.mm.fund.common.entity.FundOrder;
import org.apache.ibatis.annotations.Mapper;

import java.util.List;

@Mapper
public interface FundOrderMapper {

    FundOrder findById(String id);

    List<FundOrder> findByUserId(Long userId);

    List<FundOrder> findAll();

    int insert(FundOrder fundOrder);

    int update(FundOrder fundOrder);
}
