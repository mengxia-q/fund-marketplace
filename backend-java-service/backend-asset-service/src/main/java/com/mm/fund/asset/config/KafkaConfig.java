package com.mm.fund.asset.config;

import com.mm.fund.common.entity.FundOrder;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;
import org.springframework.kafka.config.ConcurrentKafkaListenerContainerFactory;
import org.springframework.kafka.core.ConsumerFactory;
import org.springframework.kafka.core.DefaultKafkaConsumerFactory;
import org.springframework.kafka.support.serializer.JsonDeserializer;

import java.util.HashMap;
import java.util.Map;

@Configuration
public class KafkaConfig {

    @Value("${spring.kafka.bootstrap-servers}")
    private String bootstrapAddress;

    @Primary
    @Bean("fundOrderConsumerFactory")
    public ConsumerFactory<String, FundOrder> fundOrderConsumerFactory() {
        Map<String, Object> props = new HashMap<>();
        props.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapAddress);
        props.put(ConsumerConfig.GROUP_ID_CONFIG, "fund-asset-group");

        JsonDeserializer<FundOrder> deserializer = new JsonDeserializer<>(FundOrder.class);
        deserializer.setRemoveTypeHeaders(false);
        deserializer.addTrustedPackages("com.mm.fund.common.entity");
        deserializer.setUseTypeMapperForKey(true);

        return new DefaultKafkaConsumerFactory<>(props, new StringDeserializer(), deserializer);
    }

    @Bean("fundOrderKafkaListenerContainerFactory")
    public ConcurrentKafkaListenerContainerFactory<String, FundOrder> fundOrderKafkaListenerContainerFactory() {
        ConcurrentKafkaListenerContainerFactory<String, FundOrder> factory = new ConcurrentKafkaListenerContainerFactory<>();
        factory.setConsumerFactory(fundOrderConsumerFactory());
        return factory;
    }

    @Bean("stringConsumerFactory")
    public ConsumerFactory<String, String> stringConsumerFactory() {
        Map<String, Object> props = new HashMap<>();
        props.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapAddress);
        props.put(ConsumerConfig.GROUP_ID_CONFIG, "string-group");
        return new DefaultKafkaConsumerFactory<>(props, new StringDeserializer(), new StringDeserializer());
    }
}
