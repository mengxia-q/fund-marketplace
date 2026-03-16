package com.mm.fund.common.entity;

import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDate;

@Data
public class FundSalesStats implements Serializable {

    private static final long serialVersionUID = 1L;

    private Long id;

    private String fundCode;

    private BigDecimal totalAmount;

    private LocalDate statsDate;
}
