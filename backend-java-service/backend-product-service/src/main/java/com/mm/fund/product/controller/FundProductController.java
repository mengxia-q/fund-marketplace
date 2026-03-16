package com.mm.fund.product.controller;

import com.mm.fund.common.entity.FundNetValueHistory;
import com.mm.fund.common.entity.FundProduct;
import com.mm.fund.product.service.FundNetValueHistoryService;
import com.mm.fund.product.service.FundProductService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@Validated
public class FundProductController {

    @Autowired
    private FundProductService fundProductService;

    @Autowired
    private FundNetValueHistoryService fundNetValueHistoryService;

    // Public endpoints
    @GetMapping("/public/product/list")
    public List<FundProduct> listAllProducts() {
        return fundProductService.findAll();
    }

    @GetMapping("/public/product/{id}")
    public FundProduct getProductById(@PathVariable("id") String id) {
        return fundProductService.findById(id);
    }

    @GetMapping("/public/product/code/{fundCode}")
    public FundProduct getProductByCode(@PathVariable("fundCode") String fundCode) {
        return fundProductService.findByCode(fundCode);
    }

    @GetMapping("/public/product/{fundCode}/history")
    public List<FundNetValueHistory> getNetValueHistory(@PathVariable("fundCode") String fundCode) {
        return fundNetValueHistoryService.findByFundCode(fundCode);
    }

    // Internal (Admin) endpoints
    @GetMapping("/admin/product/list")
    @PreAuthorize("hasAuthority('fund:view')")
    public List<FundProduct> listAllProductsForAdmin() {
        return fundProductService.findAll();
    }

    @PostMapping("/admin/product/add")
    @PreAuthorize("hasAuthority('fund:edit')")
    public FundProduct addProduct(@Valid @RequestBody FundProduct fundProduct) {
        return fundProductService.addProduct(fundProduct);
    }

    @PutMapping("/admin/product/update")
    @PreAuthorize("hasAuthority('fund:edit')")
    public FundProduct updateProduct(@Valid @RequestBody FundProduct fundProduct) {
        return fundProductService.updateProduct(fundProduct);
    }

    @PutMapping("/admin/product/update-net-value")
    @PreAuthorize("hasAuthority('fund:edit')")
    public FundProduct updateNetValue(@RequestParam @NotBlank String id,
            @RequestParam @NotNull java.math.BigDecimal netValue) {
        FundProduct product = fundProductService.findById(id);
        if (product != null) {
            product.setNetValue(netValue);
            return fundProductService.updateProduct(product);
        }
        return null;
    }

    @PostMapping("/admin/product/history/save")
    @PreAuthorize("hasAuthority('fund:edit')")
    public void saveNetValueHistory(@Valid @RequestBody FundNetValueHistory history) {
        fundNetValueHistoryService.save(history);
    }
}
