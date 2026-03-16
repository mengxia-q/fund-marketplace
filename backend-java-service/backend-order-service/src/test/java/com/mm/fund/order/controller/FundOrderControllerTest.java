package com.mm.fund.order.controller;

import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.order.dto.CreateOrderRequest;
import com.mm.fund.order.service.FundOrderService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class FundOrderControllerTest {

    @Mock
    private FundOrderService fundOrderService;

    @InjectMocks
    private FundOrderController fundOrderController;

    private FundOrder order;

    @BeforeEach
    void setUp() {
        order = new FundOrder();
        order.setId("1");
        order.setUserId(1L);
        order.setFundCode("FUND001");
        order.setStatus("COMPLETED");
    }

    @Test
    void testCreateOrder() {
        CreateOrderRequest request = new CreateOrderRequest();
        request.setUserId(1L);
        request.setFundCode("FUND001");
        request.setTransactionType(0);
        request.setAmount(new BigDecimal("1000"));
        request.setShares(new BigDecimal("100"));

        when(fundOrderService.createOrder(any(FundOrder.class))).thenReturn(order);

        FundOrder result = fundOrderController.createOrder(request);
        assertNotNull(result);
        verify(fundOrderService).createOrder(any(FundOrder.class));
    }

    @Test
    void testGetOrderById() {
        when(fundOrderService.findOrderById("1")).thenReturn(order);

        FundOrder result = fundOrderController.getOrderById("1");
        assertNotNull(result);
        assertEquals("1", result.getId());
        verify(fundOrderService).findOrderById("1");
    }

    @Test
    void testGetOrdersByUserId() {
        when(fundOrderService.findOrdersByUserId(1L)).thenReturn(Arrays.asList(order));

        List<FundOrder> result = fundOrderController.getOrdersByUserId(1L);
        assertEquals(1, result.size());
        verify(fundOrderService).findOrdersByUserId(1L);
    }

    @Test
    void testGetAllOrders() {
        when(fundOrderService.findAll()).thenReturn(Arrays.asList(order));

        List<FundOrder> result = fundOrderController.getAllOrders();
        assertEquals(1, result.size());
        verify(fundOrderService).findAll();
    }

    @Test
    void testUpdateOrderStatus() {
        FundOrder updatedOrder = new FundOrder();
        updatedOrder.setId("1");
        updatedOrder.setStatus("FAILED");
        when(fundOrderService.updateOrderStatus("1", "FAILED")).thenReturn(updatedOrder);

        FundOrder result = fundOrderController.updateOrderStatus("1", "FAILED");
        assertNotNull(result);
        assertEquals("FAILED", result.getStatus());
        verify(fundOrderService).updateOrderStatus("1", "FAILED");
    }

    @Test
    void testUpdateOrderStatus_InvalidId() {
        IllegalArgumentException exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderController.updateOrderStatus("", "FAILED");
        });
        assertEquals("Order ID cannot be null or empty", exception.getMessage());
    }

    @Test
    void testUpdateOrderStatus_InvalidStatus() {
        IllegalArgumentException exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderController.updateOrderStatus("1", "");
        });
        assertEquals("Status cannot be null or empty", exception.getMessage());
    }
}
