package com.mm.fund.asset.config;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.integration.channel.DirectChannel;
import org.springframework.integration.channel.QueueChannel;
import org.springframework.integration.core.MessagingTemplate;
import org.springframework.expression.spel.standard.SpelExpressionParser;
import org.springframework.integration.annotation.ServiceActivator;
import org.springframework.integration.kafka.inbound.KafkaMessageDrivenChannelAdapter;
import org.springframework.integration.kafka.outbound.KafkaProducerMessageHandler;
import org.springframework.kafka.core.ConsumerFactory;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.kafka.listener.ContainerProperties;
import org.springframework.kafka.listener.KafkaMessageListenerContainer;
import org.springframework.messaging.MessageHandler;
import org.springframework.messaging.PollableChannel;

@Configuration
public class KafkaBatchConfig {

    public static final String TOPIC_PARTITION_REQUESTS = "partition-requests";
    public static final String TOPIC_PARTITION_REPLIES = "partition-replies";
    private static final String REPLY_GROUP_ID = "partition-reply-group";

    // Channel for requests from Master to Slaves (Outbound from Master)
    @Bean
    public DirectChannel partitionRequestsOut() {
        return new DirectChannel();
    }

    // Channel for requests from Master to Slaves (Inbound on Slave)
    @Bean
    public DirectChannel partitionRequestsIn() {
        return new DirectChannel();
    }

    // Kafka outbound adapter (for Master)
    @Bean
    @ServiceActivator(inputChannel = "partitionRequestsOut")
    public MessageHandler kafkaRequestsMessageHandler(KafkaTemplate<String, String> kafkaTemplate) {
        KafkaProducerMessageHandler<String, String> handler = new KafkaProducerMessageHandler<>(kafkaTemplate);
        handler.setTopicExpression(new SpelExpressionParser().parseExpression("'".concat(TOPIC_PARTITION_REQUESTS).concat("'")));
        return handler;
    }

    // Kafka inbound adapter (for Slave)
    @Bean
    public KafkaMessageDrivenChannelAdapter<String, String> kafkaRequestsMessageDrivenChannelAdapter(
            @Qualifier("stringConsumerFactory") ConsumerFactory<String, String> consumerFactory) {
        ContainerProperties containerProperties = new ContainerProperties(TOPIC_PARTITION_REQUESTS);
        containerProperties.setGroupId("partition-request-group"); // Each slave instance will be part of this group
        KafkaMessageListenerContainer<String, String> container = new KafkaMessageListenerContainer<>(consumerFactory, containerProperties);
        KafkaMessageDrivenChannelAdapter<String, String> adapter = new KafkaMessageDrivenChannelAdapter<>(container);
        adapter.setOutputChannel(partitionRequestsIn());
        return adapter;
    }

    // Channel for replies from Slaves to Master
    @Bean
    public PollableChannel partitionRepliesIn() {
        return new QueueChannel();
    }

    // Channel for replies from Slaves to Master (Outbound from Slave)
    @Bean
    public DirectChannel partitionRepliesOut() {
        return new DirectChannel();
    }

    // Kafka inbound adapter (for Master)
    @Bean
    public KafkaMessageDrivenChannelAdapter<String, String> kafkaRepliesMessageDrivenChannelAdapter(
            @Qualifier("stringConsumerFactory") ConsumerFactory<String, String> consumerFactory) {
        ContainerProperties containerProperties = new ContainerProperties(TOPIC_PARTITION_REPLIES);
        containerProperties.setGroupId(REPLY_GROUP_ID);
        KafkaMessageListenerContainer<String, String> container = new KafkaMessageListenerContainer<>(consumerFactory, containerProperties);
        KafkaMessageDrivenChannelAdapter<String, String> adapter = new KafkaMessageDrivenChannelAdapter<>(container);
        adapter.setOutputChannel(partitionRepliesIn()); // Now correctly references the bean
        return adapter;
    }

    // Kafka outbound adapter (for Slave)
    @Bean
    @ServiceActivator(inputChannel = "partitionRepliesOut")
    public MessageHandler kafkaRepliesMessageHandler(KafkaTemplate<String, String> kafkaTemplate) {
        KafkaProducerMessageHandler<String, String> handler = new KafkaProducerMessageHandler<>(kafkaTemplate);
        handler.setTopicExpression(new SpelExpressionParser().parseExpression("headers['kafka_replyTopic']"));
        return handler;
    }

    @Bean
    public MessagingTemplate messagingTemplate() {
        return new MessagingTemplate();
    }
}
