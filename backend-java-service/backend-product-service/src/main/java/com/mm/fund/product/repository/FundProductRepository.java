package com.mm.fund.product.repository;

import com.mm.fund.common.entity.FundProduct;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface FundProductRepository extends JpaRepository<FundProduct, String> {

    Optional<FundProduct> findByCode(String code);
}
