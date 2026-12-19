package com.mm.fund.product.repository;

import com.mm.fund.common.entity.MarketIndexValue;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

@Repository
public interface MarketIndexValueRepository extends JpaRepository<MarketIndexValue, Long> {

    Optional<MarketIndexValue> findFirstByIndexCodeOrderByValueDateDesc(String indexCode);

    List<MarketIndexValue> findByIndexCodeAndValueDateGreaterThanEqualOrderByValueDateAsc(String indexCode, LocalDate from);

    boolean existsByIndexCodeAndValueDate(String indexCode, LocalDate valueDate);
}
