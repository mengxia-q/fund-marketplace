package com.mm.fund.order.service.impl;

import com.mm.fund.common.constant.TransactionType;
import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.common.entity.FundSalesStats;
import com.mm.fund.order.client.ProductFeignClient;
import com.mm.fund.order.mapper.FundOrderMapper;
import com.mm.fund.order.mapper.FundSalesStatsMapper;
import com.mm.fund.order.service.FundOrderService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
public class FundOrderServiceImpl implements FundOrderService {

    private static final String TOPIC_ORDER_CONFIRMED = "fund-order-confirmed";

    @Autowired
    private FundOrderMapper fundOrderMapper;

    @Autowired
    private FundSalesStatsMapper fundSalesStatsMapper;

    @Autowired
    private KafkaTemplate<String, FundOrder> kafkaTemplate;

    @Autowired
    private ProductFeignClient productFeignClient;

    @Override
    public FundOrder createOrder(FundOrder fundOrder) {
        fundOrder.setId(UUID.randomUUID().toString());

        int transactionTypeCode = fundOrder.getTransactionType();

        if (transactionTypeCode == TransactionType.BUY.getCode()) { // BUY
            // Per user request, BUY order is confirmed immediately
            fundOrder.setStatus("CONFIRMED");
            if (fundOrder.getAmount() == null || fundOrder.getAmount().compareTo(BigDecimal.ZERO) <= 0) {
                throw new IllegalArgumentException("Amount must be positive for BUY orders.");
            }

            // Get the current net value from product service
            com.mm.fund.common.entity.FundProduct product = productFeignClient
                    .getProductByCode(fundOrder.getFundCode());
            if (product == null || product.getNetValue() == null) {
                throw new IllegalArgumentException(
                        "Fund product not found or net value is unavailable for fund code: " + fundOrder.getFundCode());
            }

            BigDecimal transactionPrice = product.getNetValue();
            BigDecimal shares = fundOrder.getAmount().divide(transactionPrice, 4, RoundingMode.HALF_UP);

            fundOrder.setTransactionPrice(transactionPrice);
            fundOrder.setShares(shares);
            fundOrder.setConfirmedAmount(fundOrder.getAmount());

        } else if (transactionTypeCode == TransactionType.SELL.getCode()) { // SELL
            fundOrder.setStatus("SELL_PROCESSING");
            if (fundOrder.getShares() == null || fundOrder.getShares().compareTo(BigDecimal.ZERO) <= 0) {
                throw new IllegalArgumentException("Shares must be positive for SELL orders.");
            }

            // For SELL orders, we also need the current net value to calculate the
            // confirmed amount
            com.mm.fund.common.entity.FundProduct product = productFeignClient
                    .getProductByCode(fundOrder.getFundCode());
            if (product == null || product.getNetValue() == null) {
                throw new IllegalArgumentException(
                        "Fund product not found or net value is unavailable for fund code: " + fundOrder.getFundCode());
            }

            BigDecimal transactionPrice = product.getNetValue();
            BigDecimal confirmedAmount = fundOrder.getShares().multiply(transactionPrice);

            fundOrder.setTransactionPrice(transactionPrice);
            fundOrder.setConfirmedAmount(confirmedAmount);
        } else {
            throw new IllegalArgumentException("Invalid transaction type: " + transactionTypeCode);
        }

        fundOrderMapper.insert(fundOrder);

        // If order is confirmed, send to Kafka
        if ("CONFIRMED".equals(fundOrder.getStatus())) {
            logger.info("Sending confirmed order to Kafka topic {}: {}", TOPIC_ORDER_CONFIRMED, fundOrder);
            kafkaTemplate.send(TOPIC_ORDER_CONFIRMED, fundOrder);
            logger.info("Confirmed order sent to Kafka topic {}: {}", TOPIC_ORDER_CONFIRMED, fundOrder);
        }

        return fundOrder;
    }

    @Override
    public FundOrder findOrderById(String id) {
        return fundOrderMapper.findById(id);
    }

    @Override
    public List<FundOrder> findOrdersByUserId(Long userId) {

        return fundOrderMapper.findByUserId(userId);
    }

    @Override
    public List<FundOrder> findAll() {
        return fundOrderMapper.findAll();
    }

    @Override
    public FundOrder updateOrderStatus(String id, String status) {
        FundOrder fundOrder = fundOrderMapper.findById(id);
        if (fundOrder == null) {
            throw new RuntimeException("Order not found");
        }
        fundOrder.setStatus(status);
        fundOrderMapper.update(fundOrder);
        return fundOrder;
    }

    private static final Logger logger = LoggerFactory.getLogger(FundOrderServiceImpl.class);

    @Override
    public void calculateDailySalesStats() {
        logger.info("Starting calculateDailySalesStats task");
        List<FundOrder> orders = this.findAll();

        // In a real application, you would filter orders for a specific period (e.g.,
        // yesterday)
        Map<String, BigDecimal> salesByFund = orders.stream()
                .filter(order -> "CONFIRMED".equals(order.getStatus())) // consider only confirmed orders
                .collect(Collectors.groupingBy(FundOrder::getFundCode,
                        Collectors.mapping(FundOrder::getAmount,
                                Collectors.reducing(BigDecimal.ZERO, BigDecimal::add))));

        LocalDate statsDate = LocalDate.now().minusDays(1); // Assuming the job runs for the previous day

        salesByFund.forEach((fundCode, totalAmount) -> {
            FundSalesStats stats = new FundSalesStats();
            stats.setFundCode(fundCode);
            stats.setTotalAmount(totalAmount);
            stats.setStatsDate(statsDate);
            fundSalesStatsMapper.insert(stats);
        });
        logger.info("Finished calculateDailySalesStats task");
    }
}