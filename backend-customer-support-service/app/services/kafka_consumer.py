import asyncio
import json
from aiokafka import AIOKafkaConsumer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.errors import TopicAlreadyExistsError
from app.core.config import settings
from app.db.database import db
from app.services.connection_manager import manager
from loguru import logger

class KafkaConsumerService:
    def __init__(self):
        self.consumer = None
        self.task = None

    async def _ensure_topic_exists(self):
        """Create the Kafka topic if it doesn't exist."""
        logger.info(f"Checking Kafka topic with broker: {settings.KAFKA_BROKER}")
        admin_client = AIOKafkaAdminClient(
            bootstrap_servers=settings.KAFKA_BROKER
        )
        try:
            await admin_client.start()
            topic = NewTopic(
                name=settings.KAFKA_TOPIC_HANDOFF,
                num_partitions=1,
                replication_factor=1
            )
            await admin_client.create_topics([topic])
            logger.info(f"Created Kafka topic: {settings.KAFKA_TOPIC_HANDOFF}")
        except TopicAlreadyExistsError:
            logger.info(f"Kafka topic already exists: {settings.KAFKA_TOPIC_HANDOFF}")
        except Exception as e:
            logger.warning(f"Could not create topic (may already exist): {e}")
        finally:
            await admin_client.close()

    async def start(self):
        # We start the consumer in a background task to avoid blocking app startup
        # if Kafka is not available.
        self.task = asyncio.create_task(self._connect_and_consume())
        logger.info("Kafka Consumer background task initiated")

    async def _connect_and_consume(self):
        while True:
            try:
                # Ensure the topic exists before starting consumer
                await self._ensure_topic_exists()
                
                self.consumer = AIOKafkaConsumer(
                    settings.KAFKA_TOPIC_HANDOFF,
                    bootstrap_servers=settings.KAFKA_BROKER,
                    group_id="customer-support-service",
                    value_deserializer=lambda x: json.loads(x.decode('utf-8'))
                )
                await self.consumer.start()
                logger.info("Kafka Consumer started and connected")
                
                # Start consuming
                await self.consume()
                
                # If consume returns, it means we stopped or cancelled
                break
            except Exception as e:
                logger.error(f"Failed to connect/consume from Kafka: {e}. Retrying in 5 seconds...")
                if self.consumer:
                    try:
                        await self.consumer.stop()
                    except:
                        pass
                    self.consumer = None
                await asyncio.sleep(5)

    async def stop(self):
        if self.task:
            self.task.cancel()
        if self.consumer:
            await self.consumer.stop()
        logger.info("Kafka Consumer stopped")

    async def consume(self):
        try:
            async for msg in self.consumer:
                data = msg.value
                logger.info(f"Received handoff event: {data}")
                await self.handle_handoff(data)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error consuming Kafka message: {e}")

    async def handle_handoff(self, data: dict):
        session_id = data.get("session_id")
        user_id = data.get("user_id")
        
        if not session_id or not user_id:
            logger.warning("Invalid handoff data")
            return

        # 1. Update/Create session in DB
        # Check if session exists
        existing = await db.fetch_one("SELECT session_id FROM sessions WHERE session_id = $1", session_id)
        if existing:
            await db.execute(
                "UPDATE sessions SET status = 'QUEUED_FOR_HUMAN', updated_at = NOW() WHERE session_id = $1",
                session_id
            )
        else:
            await db.execute(
                "INSERT INTO sessions (session_id, user_id, status) VALUES ($1, $2, 'QUEUED_FOR_HUMAN')",
                session_id, user_id
            )

        # 2. Notify all admins
        await manager.broadcast_to_all_admins({
            "type": "NEW_SESSION",
            "session_id": session_id,
            "user_id": user_id,
            "status": "QUEUED_FOR_HUMAN"
        })

kafka_consumer = KafkaConsumerService()
