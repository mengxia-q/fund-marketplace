package com.mm.fund.asset.service;

import com.mm.fund.common.entity.FundOrder;
import com.mm.fund.common.constant.ErrorConstant;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Service;

@Service
public class OrderConsumerService {

    private static final Logger logger = LoggerFactory.getLogger(OrderConsumerService.class);

    @Autowired
    private UserAssetService userAssetService;

    @KafkaListener(topics = "fund-order-confirmed", groupId = "fund-asset-group")
    public void listenOrderConfirmed(FundOrder fundOrder) {
        logger.info("Received confirmed order from Kafka topic fund-order-confirmed: {}", fundOrder);
        try {
            userAssetService.updateAssetFromOrder(fundOrder);
            logger.info("Successfully processed confirmed order: {}", fundOrder);
        } catch (Exception e) {
            logger.error("{}, listenOrderConfirmed fail, param=>{},error=>", ErrorConstant.DB_ERROR, fundOrder, e);
        }
    }
}
