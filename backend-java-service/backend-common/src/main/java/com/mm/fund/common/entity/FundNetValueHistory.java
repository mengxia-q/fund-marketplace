package com.mm.fund.common.entity;

import jakarta.persistence.*;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDate;

@Data
@Entity
@Table(name = "fund_net_value_history")
public class FundNetValueHistory implements Serializable {

    private static final long serialVersionUID = 1L;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @NotBlank(message = "Fund code cannot be blank")
    @Column(name = "fund_code")
    private String fundCode;

    @NotNull(message = "Net value cannot be null")
    @Column(name = "net_value")
    private BigDecimal netValue;

    @NotNull(message = "Value date cannot be null")
    @Column(name = "value_date")
    private LocalDate valueDate;
}
