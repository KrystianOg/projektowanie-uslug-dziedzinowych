import os
import aio_pika
import json
import asyncio
from risk_validator import RiskValidator
from trade_executor import TradeExecutor

from models import Signal


import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [trade-executor] %(levelname)s %(message)s"
)
logger = logging.getLogger(__name__)

risk_validator = RiskValidator()
trade_executor = TradeExecutor()

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST")
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS")
SIGNAL_QUEUE_NAME = os.getenv("SIGNAL_QUEUE_NAME", "signal.trade_executor")

RABBITMQ_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}/"


async def consume_signals():
    logger.info(f"Connecting to RabbitMQ at {RABBITMQ_URL}")
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    channel = await connection.channel()
    queue = await channel.declare_queue(SIGNAL_QUEUE_NAME, durable=True)
    logger.info(f"Listening for signals on queue '{SIGNAL_QUEUE_NAME}'")

    async with queue.iterator() as q:
        async for message in q:
            async with message.process():
                signal_dict = json.loads(message.body)
                logger.info(
                    f"Received signal: {signal_dict.get('symbol')} {signal_dict.get('action')} confidence={signal_dict.get('confidence')}"
                )
                signal = Signal.from_dict(signal_dict)

                if signal is None:
                    logger.warning("Signal validation failed, skipping")
                    continue

                if not risk_validator.is_safe(signal):
                    logger.warning(
                        f"Signal failed risk validation: {signal.symbol} confidence={signal.confidence}"
                    )
                    continue

                await trade_executor.order(signal)


if __name__ == "__main__":
    asyncio.run(consume_signals())
