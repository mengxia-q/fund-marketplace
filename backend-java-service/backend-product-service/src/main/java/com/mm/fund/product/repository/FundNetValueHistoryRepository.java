package com.mm.fund.product.repository;

import com.mm.fund.common.entity.FundNetValueHistory;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface FundNetValueHistoryRepository extends JpaRepository<FundNetValueHistory, Long> {

    List<FundNetValueHistory> findByFundCodeOrderByValueDateDesc(String fundCode);

    boolean existsByFundCodeAndValueDate(String fundCode, java.time.LocalDate valueDate);
}
