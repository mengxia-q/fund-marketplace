package com.mm.fund.product.controller;

import com.mm.fund.common.entity.FundNetValueHistory;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.product.service.FundNetValueHistoryService;
import com.mm.fund.product.service.FundProductService;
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
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doNothing;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class FundProductControllerTest {

    @Mock
    private FundProductService fundProductService;

    @Mock
    private FundNetValueHistoryService fundNetValueHistoryService;

    @InjectMocks
    private FundProductController fundProductController;

    private FundProduct product;

    @BeforeEach
    void setUp() {
        product = new FundProduct();
        product.setId("1");
        product.setCode("FUND001");
        product.setNetValue(new BigDecimal("1.50"));
    }

    @Test
    void testListAllProducts() {
        when(fundProductService.findAll()).thenReturn(Arrays.asList(product));

        List<FundProduct> result = fundProductController.listAllProducts();
        assertEquals(1, result.size());
        verify(fundProductService).findAll();
    }

    @Test
    void testGetProductById() {
        when(fundProductService.findById("1")).thenReturn(product);

        FundProduct result = fundProductController.getProductById("1");
        assertNotNull(result);
        assertEquals("FUND001", result.getCode());
        verify(fundProductService).findById("1");
    }

    @Test
    void testGetProductByCode() {
        when(fundProductService.findByCode("FUND001")).thenReturn(product);

        FundProduct result = fundProductController.getProductByCode("FUND001");
        assertNotNull(result);
        assertEquals("1", result.getId());
        verify(fundProductService).findByCode("FUND001");
    }

    @Test
    void testGetNetValueHistory() {
        FundNetValueHistory history = new FundNetValueHistory();
        history.setFundCode("FUND001");
        when(fundNetValueHistoryService.findByFundCode("FUND001")).thenReturn(Arrays.asList(history));

        List<FundNetValueHistory> result = fundProductController.getNetValueHistory("FUND001");
        assertEquals(1, result.size());
        verify(fundNetValueHistoryService).findByFundCode("FUND001");
    }

    @Test
    void testListAllProductsForAdmin() {
        when(fundProductService.findAll()).thenReturn(Arrays.asList(product));

        List<FundProduct> result = fundProductController.listAllProductsForAdmin();
        assertEquals(1, result.size());
        verify(fundProductService).findAll();
    }

    @Test
    void testAddProduct() {
        when(fundProductService.addProduct(product)).thenReturn(product);

        FundProduct result = fundProductController.addProduct(product);
        assertNotNull(result);
        verify(fundProductService).addProduct(product);
    }

    @Test
    void testUpdateProduct() {
        when(fundProductService.updateProduct(product)).thenReturn(product);

        FundProduct result = fundProductController.updateProduct(product);
        assertNotNull(result);
        verify(fundProductService).updateProduct(product);
    }

    @Test
    void testUpdateNetValue() {
        BigDecimal newNetValue = new BigDecimal("2.00");
        FundProduct updatedProduct = new FundProduct();
        updatedProduct.setId("1");
        updatedProduct.setCode("FUND001");
        updatedProduct.setNetValue(newNetValue);

        when(fundProductService.findById("1")).thenReturn(product);
        when(fundProductService.updateProduct(any(FundProduct.class))).thenReturn(updatedProduct);

        FundProduct result = fundProductController.updateNetValue("1", newNetValue);
        assertNotNull(result);
        assertEquals(newNetValue, result.getNetValue());
        verify(fundProductService).findById("1");
        verify(fundProductService).updateProduct(product);
    }

    @Test
    void testUpdateNetValue_NotFound() {
        when(fundProductService.findById("2")).thenReturn(null);

        FundProduct result = fundProductController.updateNetValue("2", new BigDecimal("2.00"));
        assertNull(result);
        verify(fundProductService).findById("2");
    }

    @Test
    void testSaveNetValueHistory() {
        FundNetValueHistory history = new FundNetValueHistory();
        history.setFundCode("FUND001");
        doNothing().when(fundNetValueHistoryService).save(history);

        fundProductController.saveNetValueHistory(history);
        verify(fundNetValueHistoryService).save(history);
    }
}
