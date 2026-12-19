package com.mm.fund.order.controller;

import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.order.dto.CreateOrderRequest;
import com.mm.fund.order.service.FundOrderService;
import com.mm.fund.util.JwtUtil;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * User order endpoints require a user access token and always act for the user in that token:
 * the user id is never taken from the path or the request body.
 */
@RestController
@Validated
public class FundOrderController {

    private final FundOrderService fundOrderService;
    private final JwtUtil jwtUtil;

    public FundOrderController(FundOrderService fundOrderService, JwtUtil jwtUtil) {
        this.fundOrderService = fundOrderService;
        this.jwtUtil = jwtUtil;
    }

    @PostMapping("/order/create")
    public FundOrder createOrder(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization,
                                 @Valid @RequestBody CreateOrderRequest createOrderRequest) {
        FundOrder fundOrder = new FundOrder();
        fundOrder.setUserId(currentUserId(authorization));
        fundOrder.setFundCode(createOrderRequest.getFundCode());
        fundOrder.setTransactionType(createOrderRequest.getTransactionType());
        fundOrder.setAmount(createOrderRequest.getAmount());
        fundOrder.setShares(createOrderRequest.getShares());
        return fundOrderService.createOrder(fundOrder);
    }

    @GetMapping("/order/my")
    public List<FundOrder> getMyOrders(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return fundOrderService.findOrdersByUserId(currentUserId(authorization));
    }

    /** Someone else's order is reported as not found, so order ids cannot be probed. */
    @GetMapping("/order/{id}")
    public FundOrder getMyOrderById(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization,
                                    @PathVariable("id") String id) {
        FundOrder order = fundOrderService.findOrderById(id);
        if (order == null || !currentUserId(authorization).equals(order.getUserId())) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Order not found");
        }
        return order;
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

    private Long currentUserId(String authorization) {
        // The security filter has already verified the token; this only reads its userId claim.
        Long userId = jwtUtil.extractUserIdFromBearer(authorization);
        if (userId == null) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "A user access token is required");
        }
        return userId;
    }
}
