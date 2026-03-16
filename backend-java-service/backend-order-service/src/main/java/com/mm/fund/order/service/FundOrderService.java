package com.mm.fund.order.service;

import com.mm.fund.common.entity.FundOrder;

import java.util.List;

public interface FundOrderService {

    FundOrder createOrder(FundOrder fundOrder);

    FundOrder findOrderById(String id);

    List<FundOrder> findOrdersByUserId(Long userId);

    List<FundOrder> findAll();

    FundOrder updateOrderStatus(String id, String status);

    void calculateDailySalesStats();
}
