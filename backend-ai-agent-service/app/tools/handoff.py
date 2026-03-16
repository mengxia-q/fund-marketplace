from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from aiokafka import AIOKafkaProducer
import json
import asyncio
from app.core.config import settings
from loguru import logger

@tool
async def handoff_to_human(reason: str, config: RunnableConfig):
    """
    Call this tool when the user explicitly asks to speak to a human agent, 
    or when you are unable to help the user after multiple attempts.
    
    Args:
        reason: The reason for handing off to a human.
    """
    session_id = config["configurable"].get("thread_id")
    user_id = config["configurable"].get("user_id", "unknown")
    
    logger.info(f"Triggering handoff for session {session_id}: {reason}")
    
    producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_broker_url
    )
    
    try:
        await producer.start()
        message = {
            "session_id": session_id,
            "user_id": user_id,
            "reason": reason,
            "timestamp": asyncio.get_event_loop().time()
        }
        await producer.send_and_wait(
            "customer-support-handoff", 
            json.dumps(message).encode('utf-8')
        )
        logger.info("Handoff event sent to Kafka")
    except Exception as e:
        logger.error(f"Failed to send handoff event: {e}")
        return f"Error triggering handoff: {e}"
    finally:
        await producer.stop()
        
    return "Handoff request sent successfully. A human agent will join shortly."
