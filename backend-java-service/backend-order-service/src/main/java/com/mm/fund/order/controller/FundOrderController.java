package com.mm.fund.order.controller;

import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.order.dto.CreateOrderRequest;
import com.mm.fund.order.service.FundOrderService;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.validation.annotation.Validated;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@Validated
public class FundOrderController {

    @Autowired
    private FundOrderService fundOrderService;

    @PostMapping("/public/order/create")
    public FundOrder createOrder(@Valid @RequestBody CreateOrderRequest createOrderRequest) {
        FundOrder fundOrder = new FundOrder();
        fundOrder.setUserId(createOrderRequest.getUserId());
        fundOrder.setFundCode(createOrderRequest.getFundCode());
        fundOrder.setTransactionType(createOrderRequest.getTransactionType());
        fundOrder.setAmount(createOrderRequest.getAmount());
        fundOrder.setShares(createOrderRequest.getShares());
        return fundOrderService.createOrder(fundOrder);
    }

    @GetMapping("/public/order/{id}")
    public FundOrder getOrderById(@PathVariable("id") String id) {
        return fundOrderService.findOrderById(id);
    }

    @GetMapping("/public/order/user/{userId}")
    public List<FundOrder> getOrdersByUserId(@PathVariable("userId") Long userId) {
        return fundOrderService.findOrdersByUserId(userId);
    }

    @GetMapping("/admin/order/all")
    @PreAuthorize("hasAuthority('order:view')")
    public List<FundOrder> getAllOrders() {
        return fundOrderService.findAll();
    }

    // This would be called by an internal service or admin
    @PutMapping("/admin/order/update-status/{id}")
    @PreAuthorize("hasAuthority('order:edit')")
    public FundOrder updateOrderStatus(@PathVariable String id, @RequestParam String status) {
        // Validate the parameters manually or with custom validation
        if (id == null || id.trim().isEmpty()) {
            throw new IllegalArgumentException("Order ID cannot be null or empty");
        }
        if (status == null || status.trim().isEmpty()) {
            throw new IllegalArgumentException("Status cannot be null or empty");
        }
        return fundOrderService.updateOrderStatus(id, status);
    }
}
