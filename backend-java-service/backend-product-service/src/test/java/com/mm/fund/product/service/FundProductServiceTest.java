package com.mm.fund.product.service;

import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.product.repository.FundProductRepository;
import com.mm.fund.product.service.impl.FundProductServiceImpl;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.core.ValueOperations;

import java.math.BigDecimal;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.mockito.Mockito.lenient;

@ExtendWith(MockitoExtension.class)
class FundProductServiceTest {

    @Mock
    private FundProductRepository fundProductRepository;

    @Mock
    private RedisTemplate<String, Object> redisTemplate;

    @Mock
    private ValueOperations<String, Object> valueOps;

    @InjectMocks
    private FundProductServiceImpl fundProductService;

    private FundProduct fundProduct;

    @BeforeEach
    void setUp() {
        fundProduct = new FundProduct();
        fundProduct.setId("1");
        fundProduct.setCode("FUND001");
        fundProduct.setName("Test Fund");
        fundProduct.setNetValue(new BigDecimal("1.2345"));

        // Set common RedisTemplate behavior, use lenient mode to prevent unnecessary
        // stubbing errors
        lenient().when(redisTemplate.opsForValue()).thenReturn(valueOps);
    }

    @Test
    void testFindAll() {
        // Given
        List<FundProduct> expectedProducts = Arrays.asList(fundProduct);
        when(valueOps.get("fund:product:all")).thenReturn(null); // Cache miss
        when(fundProductRepository.findAll()).thenReturn(expectedProducts);

        // When
        List<FundProduct> result = fundProductService.findAll();

        // Then
        assertEquals(1, result.size());
        assertEquals("FUND001", result.get(0).getCode());
        verify(fundProductRepository).findAll();
        verify(valueOps).get("fund:product:all");
        verify(valueOps).set(eq("fund:product:all"), any(List.class), eq(1L), any(TimeUnit.class));
    }

    @Test
    void testFindById() {
        // Given
        when(valueOps.get("fund:product:id:1")).thenReturn(null); // Cache miss
        when(fundProductRepository.findById("1")).thenReturn(Optional.of(fundProduct));

        // When
        FundProduct result = fundProductService.findById("1");

        // Then
        assertNotNull(result);
        assertEquals("1", result.getId());
        verify(valueOps).get("fund:product:id:1");
        verify(fundProductRepository).findById("1");
        verify(valueOps).set(eq("fund:product:id:1"), any(FundProduct.class), eq(24L), any(TimeUnit.class));
    }

    @Test
    void testFindByCode() {
        // Given
        when(fundProductRepository.findByCode("FUND001")).thenReturn(Optional.of(fundProduct));

        // When
        FundProduct result = fundProductService.findByCode("FUND001");

        // Then
        assertNotNull(result);
        assertEquals("FUND001", result.getCode());
        verify(fundProductRepository).findByCode("FUND001");
    }

    @Test
    void testAddProduct() {
        // Given
        when(fundProductRepository.save(any(FundProduct.class))).thenReturn(fundProduct);

        // When
        FundProduct result = fundProductService.addProduct(fundProduct);

        // Then
        assertNotNull(result);
        assertEquals("FUND001", result.getCode());
        verify(fundProductRepository).save(any(FundProduct.class));
        verify(redisTemplate).delete(eq("fund:product:all")); // Verify cache deletion after adding product
    }

    @Test
    void testUpdateProduct() {
        // Given
        FundProduct updatedProduct = new FundProduct();
        updatedProduct.setId("1");
        updatedProduct.setCode("FUND001");
        when(fundProductRepository.save(any(FundProduct.class))).thenReturn(updatedProduct);
        when(fundProductRepository.findById("1")).thenReturn(Optional.of(updatedProduct));

        // When
        FundProduct result = fundProductService.updateProduct(fundProduct);

        // Then
        assertNotNull(result);
        assertEquals("FUND001", result.getCode());
        verify(fundProductRepository).save(any(FundProduct.class));
        verify(fundProductRepository).findById("1");
        verify(redisTemplate).delete(eq("fund:product:all")); // Verify cache deletion after updating product
        verify(redisTemplate).delete(eq("fund:product:id:1")); // Verify specific product cache deletion after updating
                                                                // product
    }

    @Test
    void testFindById_CacheHit() {
        when(valueOps.get("fund:product:id:1")).thenReturn(fundProduct);

        FundProduct result = fundProductService.findById("1");

        assertNotNull(result);
        assertEquals("1", result.getId());
        verify(valueOps).get("fund:product:id:1");
        verify(fundProductRepository, never()).findById(anyString());
    }

    @Test
    void testFindById_CacheHitNullPlaceholder() {
        when(valueOps.get("fund:product:id:1")).thenReturn("NULL");

        FundProduct result = fundProductService.findById("1");

        assertNull(result);
        verify(valueOps).get("fund:product:id:1");
        verify(fundProductRepository, never()).findById(anyString());
    }

    @Test
    void testFindById_CacheMissAndDbEmpty() {
        when(valueOps.get("fund:product:id:1")).thenReturn(null);
        when(fundProductRepository.findById("1")).thenReturn(Optional.empty());

        FundProduct result = fundProductService.findById("1");

        assertNull(result);
        verify(valueOps).set("fund:product:id:1", "NULL", 5L, TimeUnit.MINUTES);
    }

    @Test
    void testFindAll_CacheHit() {
        List<FundProduct> expectedProducts = Arrays.asList(fundProduct);
        when(valueOps.get("fund:product:all")).thenReturn(expectedProducts);

        List<FundProduct> result = fundProductService.findAll();

        assertEquals(1, result.size());
        verify(fundProductRepository, never()).findAll();
    }

    @Mock
    private FundNetValueHistoryService fundNetValueHistoryService;

    @Test
    void testUpdateNetValues() {
        // Given
        List<FundProduct> products = Arrays.asList(fundProduct);
        when(valueOps.get("fund:product:all")).thenReturn(products); // Used in findAll()
        
        FundProduct updatedProduct = new FundProduct();
        updatedProduct.setId("1");
        updatedProduct.setCode("FUND001");
        when(fundProductRepository.save(any(FundProduct.class))).thenReturn(updatedProduct);
        when(fundProductRepository.findById("1")).thenReturn(Optional.of(updatedProduct));

        // When
        fundProductService.updateNetValues();

        // Then
        verify(fundProductRepository, atLeastOnce()).save(any(FundProduct.class));
        verify(fundNetValueHistoryService, times(1)).save(any());
        verify(redisTemplate, atLeastOnce()).delete(eq("fund:product:all"));
        verify(redisTemplate, atLeastOnce()).delete(eq("fund:product:id:1"));
    }
}