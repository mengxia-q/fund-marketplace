package com.mm.fund.order.service;

import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.order.client.ProductFeignClient;
import com.mm.fund.order.mapper.FundOrderMapper;
import com.mm.fund.order.service.impl.FundOrderServiceImpl;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.kafka.core.KafkaTemplate;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class FundOrderServiceTest {

    @Mock
    private FundOrderMapper fundOrderMapper;

    @Mock
    private ProductFeignClient productFeignClient;

    @Mock
    private KafkaTemplate<String, FundOrder> kafkaTemplate;

    @InjectMocks
    private FundOrderServiceImpl fundOrderService;

    private FundOrder fundOrder;

    @BeforeEach
    void setUp() {
        fundOrder = new FundOrder();
        fundOrder.setId("ORDER001");
        fundOrder.setUserId(100L);
        fundOrder.setFundCode("FUND001");
        fundOrder.setAmount(new BigDecimal("1000"));
        fundOrder.setTransactionType(0); // 0 for BUY
        fundOrder.setStatus("PENDING");
    }

    @Test
    void testFindOrderById() {
        // Given
        when(fundOrderMapper.findById("ORDER001")).thenReturn(fundOrder);

        // When
        FundOrder result = fundOrderService.findOrderById("ORDER001");

        // Then
        assertNotNull(result);
        assertEquals("ORDER001", result.getId());
        verify(fundOrderMapper).findById("ORDER001");
    }

    @Test
    void testFindOrdersByUserId() {
        // Given
        List<FundOrder> expectedOrders = Arrays.asList(fundOrder);
        when(fundOrderMapper.findByUserId(100L)).thenReturn(expectedOrders);

        // When
        List<FundOrder> result = fundOrderService.findOrdersByUserId(100L);

        // Then
        assertEquals(1, result.size());
        assertEquals(100L, result.get(0).getUserId());
        verify(fundOrderMapper).findByUserId(100L);
    }

    @Test
    void testFindAll() {
        // Given
        List<FundOrder> expectedOrders = Arrays.asList(fundOrder);
        when(fundOrderMapper.findAll()).thenReturn(expectedOrders);

        // When
        List<FundOrder> result = fundOrderService.findAll();

        // Then
        assertEquals(1, result.size());
        verify(fundOrderMapper).findAll();
    }

    @Test
    void testUpdateOrderStatus() {
        // Given
        when(fundOrderMapper.update(any(FundOrder.class))).thenReturn(1);
        when(fundOrderMapper.findById("ORDER001")).thenReturn(fundOrder);

        // When
        FundOrder result = fundOrderService.updateOrderStatus("ORDER001", "CONFIRMED");

        // Then
        assertNotNull(result);
        assertEquals("CONFIRMED", result.getStatus());
        verify(fundOrderMapper).update(any(FundOrder.class));
    }

    @Test
    void testCreateOrder() {
        // Given
        when(productFeignClient.getProductByCode("FUND001")).thenReturn(createMockFundProduct());
        when(fundOrderMapper.insert(any(FundOrder.class))).thenReturn(1);

        // When
        FundOrder result = fundOrderService.createOrder(fundOrder);

        // Then
        assertNotNull(result);
        assertEquals("CONFIRMED", result.getStatus()); // BUY orders are confirmed immediately
        verify(fundOrderMapper).insert(any(FundOrder.class));
        verify(productFeignClient).getProductByCode("FUND001");
    }
    
    private com.mm.fund.common.entity.FundProduct createMockFundProduct() {
        com.mm.fund.common.entity.FundProduct product = new com.mm.fund.common.entity.FundProduct();
        product.setCode("FUND001");
        product.setNetValue(new BigDecimal("1.5000")); // Mock net value
        return product;
    }

    @Test
    void testCreateOrder_Buy_InvalidAmount() {
        fundOrder.setAmount(BigDecimal.ZERO);
        Exception exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderService.createOrder(fundOrder);
        });
        assertEquals("Amount must be positive for BUY orders.", exception.getMessage());
    }

    @Test
    void testCreateOrder_Buy_ProductNotFound() {
        when(productFeignClient.getProductByCode("FUND001")).thenReturn(null);
        Exception exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderService.createOrder(fundOrder);
        });
        assertEquals("Fund product not found or net value is unavailable for fund code: FUND001", exception.getMessage());
    }

    @Test
    void testCreateOrder_Sell() {
        // Given
        fundOrder.setTransactionType(1); // SELL
        fundOrder.setShares(new BigDecimal("500"));
        when(productFeignClient.getProductByCode("FUND001")).thenReturn(createMockFundProduct());
        when(fundOrderMapper.insert(any(FundOrder.class))).thenReturn(1);

        // When
        FundOrder result = fundOrderService.createOrder(fundOrder);

        // Then
        assertNotNull(result);
        assertEquals("SELL_PROCESSING", result.getStatus());
        assertEquals(new BigDecimal("750.0000"), result.getConfirmedAmount()); // 500 * 1.5
        verify(fundOrderMapper).insert(any(FundOrder.class));
        verify(productFeignClient).getProductByCode("FUND001");
    }

    @Test
    void testCreateOrder_Sell_InvalidShares() {
        fundOrder.setTransactionType(1); // SELL
        fundOrder.setShares(BigDecimal.ZERO);
        Exception exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderService.createOrder(fundOrder);
        });
        assertEquals("Shares must be positive for SELL orders.", exception.getMessage());
    }

    @Test
    void testCreateOrder_Sell_ProductNotFound() {
        fundOrder.setTransactionType(1); // SELL
        fundOrder.setShares(new BigDecimal("500"));
        when(productFeignClient.getProductByCode("FUND001")).thenReturn(null);
        Exception exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderService.createOrder(fundOrder);
        });
        assertEquals("Fund product not found or net value is unavailable for fund code: FUND001", exception.getMessage());
    }

    @Test
    void testCreateOrder_InvalidTransactionType() {
        fundOrder.setTransactionType(99); // Unknown
        Exception exception = assertThrows(IllegalArgumentException.class, () -> {
            fundOrderService.createOrder(fundOrder);
        });
        assertEquals("Invalid transaction type: 99", exception.getMessage());
    }

    @Test
    void testUpdateOrderStatus_OrderNotFound() {
        when(fundOrderMapper.findById("NON_EXISTING")).thenReturn(null);
        Exception exception = assertThrows(RuntimeException.class, () -> {
            fundOrderService.updateOrderStatus("NON_EXISTING", "CONFIRMED");
        });
        assertEquals("Order not found", exception.getMessage());
    }

    @Mock
    private com.mm.fund.order.mapper.FundSalesStatsMapper fundSalesStatsMapper;

    @Test
    void testCalculateDailySalesStats() {
        // Given
        FundOrder confirmedOrder = new FundOrder();
        confirmedOrder.setFundCode("FUND001");
        confirmedOrder.setAmount(new BigDecimal("1000"));
        confirmedOrder.setStatus("CONFIRMED");

        FundOrder pendingOrder = new FundOrder();
        pendingOrder.setFundCode("FUND001");
        pendingOrder.setAmount(new BigDecimal("500"));
        pendingOrder.setStatus("PENDING");

        List<FundOrder> orders = Arrays.asList(confirmedOrder, pendingOrder);
        when(fundOrderMapper.findAll()).thenReturn(orders);

        // When
        fundOrderService.calculateDailySalesStats();

        // Then
        verify(fundSalesStatsMapper, times(1)).insert(any());
    }
}