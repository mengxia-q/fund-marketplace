package com.mm.fund.product.service.impl;

import com.mm.fund.common.entity.FundNetValueHistory;
import com.mm.fund.product.repository.FundNetValueHistoryRepository;
import com.mm.fund.product.service.FundNetValueHistoryService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class FundNetValueHistoryServiceImpl implements FundNetValueHistoryService {

    private static final Logger logger = LoggerFactory.getLogger(FundNetValueHistoryServiceImpl.class);

    @Autowired
    private FundNetValueHistoryRepository fundNetValueHistoryRepository;

    @Override
    public void save(FundNetValueHistory history) {
        // Replicate INSERT IGNORE behavior: only save if no record exists for this fundCode + valueDate
        if (!fundNetValueHistoryRepository.existsByFundCodeAndValueDate(history.getFundCode(), history.getValueDate())) {
            fundNetValueHistoryRepository.save(history);
        } else {
            logger.debug("Net value history already exists for fundCode={}, valueDate={}, skipping.",
                    history.getFundCode(), history.getValueDate());
        }
    }

    @Override
    public List<FundNetValueHistory> findByFundCode(String fundCode) {
        return fundNetValueHistoryRepository.findByFundCodeOrderByValueDateDesc(fundCode);
    }
}
