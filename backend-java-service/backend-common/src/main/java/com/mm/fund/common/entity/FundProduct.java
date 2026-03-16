package com.mm.fund.common.entity;

import jakarta.persistence.*;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@Entity
@Table(name = "fund_product")
public class FundProduct implements Serializable {

    private static final long serialVersionUID = 1L;

    @Id
    private String id;

    @NotBlank(message = "Fund name cannot be blank")
    @Column(name = "name")
    private String name;

    @NotBlank(message = "Fund code cannot be blank")
    @Column(name = "code")
    private String code;

    @NotBlank(message = "Fund type cannot be blank")
    @Column(name = "type")
    private String type;

    @NotNull(message = "Net value cannot be null")
    @Column(name = "net_value")
    private BigDecimal netValue;

    @Column(name = "daily_growth_rate")
    private BigDecimal dailyGrowthRate;

    @NotNull(message = "Risk level cannot be null")
    @Column(name = "risk_level")
    private Integer riskLevel;

    @NotBlank(message = "Status cannot be blank")
    @Column(name = "status")
    private String status; // e.g., 'ON_SHELF', 'OFF_SHELF'

    @NotBlank(message = "Issuing company cannot be blank")
    @Column(name = "issuing_company")
    private String issuingCompany;

    @Column(name = "description")
    private String description;

    @Column(name = "create_time")
    private LocalDateTime createTime;

    @Column(name = "update_time")
    private LocalDateTime updateTime;
}
