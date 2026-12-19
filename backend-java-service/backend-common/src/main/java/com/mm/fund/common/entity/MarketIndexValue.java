package com.mm.fund.common.entity;

import jakarta.persistence.*;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDate;

/** One daily close of a market index, as published by FRED. */
@Data
@Entity
@Table(name = "market_index_history")
public class MarketIndexValue implements Serializable {

    private static final long serialVersionUID = 1L;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** FRED series id, for example SP500. */
    @Column(name = "index_code", nullable = false)
    private String indexCode;

    @Column(name = "value_date", nullable = false)
    private LocalDate valueDate;

    @Column(name = "close_value", nullable = false)
    private BigDecimal closeValue;
}
