package com.mm.fund.product.service;

import com.mm.fund.common.entity.FundNetValueHistory;
import com.mm.fund.product.repository.FundNetValueHistoryRepository;
import com.mm.fund.product.service.impl.FundNetValueHistoryServiceImpl;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.LocalDate;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class FundNetValueHistoryServiceTest {

    @Mock
    private FundNetValueHistoryRepository fundNetValueHistoryRepository;

    @InjectMocks
    private FundNetValueHistoryServiceImpl fundNetValueHistoryService;

    private FundNetValueHistory history;

    @BeforeEach
    void setUp() {
        history = new FundNetValueHistory();
        history.setFundCode("FUND001");
        history.setValueDate(LocalDate.of(2023, 10, 1));
    }

    @Test
    void testSave_NotExists() {
        when(fundNetValueHistoryRepository.existsByFundCodeAndValueDate("FUND001", LocalDate.of(2023, 10, 1))).thenReturn(false);
        when(fundNetValueHistoryRepository.save(history)).thenReturn(history);

        fundNetValueHistoryService.save(history);

        verify(fundNetValueHistoryRepository).existsByFundCodeAndValueDate("FUND001", LocalDate.of(2023, 10, 1));
        verify(fundNetValueHistoryRepository).save(history);
    }

    @Test
    void testSave_Exists() {
        when(fundNetValueHistoryRepository.existsByFundCodeAndValueDate("FUND001", LocalDate.of(2023, 10, 1))).thenReturn(true);

        fundNetValueHistoryService.save(history);

        verify(fundNetValueHistoryRepository).existsByFundCodeAndValueDate("FUND001", LocalDate.of(2023, 10, 1));
        verify(fundNetValueHistoryRepository, never()).save(history);
    }

    @Test
    void testFindByFundCode() {
        when(fundNetValueHistoryRepository.findByFundCodeOrderByValueDateDesc("FUND001")).thenReturn(Arrays.asList(history));

        List<FundNetValueHistory> result = fundNetValueHistoryService.findByFundCode("FUND001");

        assertEquals(1, result.size());
        assertEquals("FUND001", result.get(0).getFundCode());
        verify(fundNetValueHistoryRepository).findByFundCodeOrderByValueDateDesc("FUND001");
    }
}
