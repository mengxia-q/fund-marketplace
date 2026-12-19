package com.mm.fund.order.controller;

import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.order.dto.CreateOrderRequest;
import com.mm.fund.order.service.FundOrderService;
import com.mm.fund.util.JwtUtil;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.ArgumentCaptor;
import org.springframework.web.server.ResponseStatusException;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class FundOrderControllerTest {

    @Mock
    private FundOrderService fundOrderService;

    @Mock
    private JwtUtil jwtUtil;

    private static final String AUTH = "Bearer tok";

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
    void createOrderIsPlacedForTheTokenUser() {
        CreateOrderRequest request = new CreateOrderRequest();
        request.setFundCode("FUND001");
        request.setTransactionType(0);
        request.setAmount(new BigDecimal("1000"));
        request.setShares(new BigDecimal("100"));

        when(jwtUtil.extractUserIdFromBearer(AUTH)).thenReturn(1L);
        when(fundOrderService.createOrder(any(FundOrder.class))).thenReturn(order);

        FundOrder result = fundOrderController.createOrder(AUTH, request);
        assertNotNull(result);
        ArgumentCaptor<FundOrder> placed = ArgumentCaptor.forClass(FundOrder.class);
        verify(fundOrderService).createOrder(placed.capture());
        assertEquals(1L, placed.getValue().getUserId());
    }

    @Test
    void createOrderWithoutUserTokenIsRejected() {
        when(jwtUtil.extractUserIdFromBearer("Bearer admintok")).thenReturn(null);

        assertThrows(ResponseStatusException.class,
                () -> fundOrderController.createOrder("Bearer admintok", new CreateOrderRequest()));
        verify(fundOrderService, never()).createOrder(any());
    }

    @Test
    void ownOrderIsReturned() {
        when(jwtUtil.extractUserIdFromBearer(AUTH)).thenReturn(1L);
        when(fundOrderService.findOrderById("1")).thenReturn(order);

        FundOrder result = fundOrderController.getMyOrderById(AUTH, "1");
        assertEquals("1", result.getId());
    }

    @Test
    void someoneElsesOrderIsNotFound() {
        when(jwtUtil.extractUserIdFromBearer(AUTH)).thenReturn(2L);
        when(fundOrderService.findOrderById("1")).thenReturn(order); // owned by user 1

        assertThrows(ResponseStatusException.class, () -> fundOrderController.getMyOrderById(AUTH, "1"));
    }

    @Test
    void myOrdersUseTheTokenUser() {
        when(jwtUtil.extractUserIdFromBearer(AUTH)).thenReturn(1L);
        when(fundOrderService.findOrdersByUserId(1L)).thenReturn(Arrays.asList(order));

        List<FundOrder> result = fundOrderController.getMyOrders(AUTH);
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
