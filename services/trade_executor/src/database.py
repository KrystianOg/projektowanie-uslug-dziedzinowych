import os
from typing import Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def save_trade(
    symbol: str,
    alpaca_symbol: str,
    action: str,
    quantity: float,
    confidence: float,
    status: str = "submitted",
    alpaca_order_id: Optional[str] = None,
    error_message: Optional[str] = None,
    signal_id: Optional[int] = None,
) -> Optional[int]:
    """Save an executed trade to the database and return its ID."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    INSERT INTO trades (
                        signal_id, symbol, alpaca_symbol, action, quantity,
                        confidence, status, alpaca_order_id, error_message
                    )
                    VALUES (
                        :signal_id, :symbol, :alpaca_symbol, :action, :quantity,
                        :confidence, :status, :alpaca_order_id, :error_message
                    )
                    RETURNING id
                """),
                {
                    "signal_id": signal_id,
                    "symbol": symbol,
                    "alpaca_symbol": alpaca_symbol,
                    "action": action,
                    "quantity": quantity,
                    "confidence": confidence,
                    "status": status,
                    "alpaca_order_id": alpaca_order_id,
                    "error_message": error_message,
                },
            )
            await session.commit()
            trade_id = result.fetchone()[0]
            logger.info(
                "Saved trade id=%s: %s %s quantity=%.6f",
                trade_id,
                alpaca_symbol,
                action,
                quantity,
            )
            return trade_id
    except Exception as exc:
        logger.error("Failed to save trade: %s", exc)
        return None


async def find_signal_by_data(
    symbol: str, action: str, timestamp_str: str
) -> Optional[int]:
    """Find a signal ID by matching symbol, action, and timestamp."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    SELECT id FROM signals
                    WHERE symbol = :symbol
                    AND action = :action
                    AND timestamp::text LIKE :timestamp_pattern
                    ORDER BY created_at DESC
                    LIMIT 1
                """),
                {
                    "symbol": symbol,
                    "action": action,
                    # Match timestamp prefix (allows for some formatting differences)
                    "timestamp_pattern": f"{timestamp_str[:19]}%",
                },
            )
            row = result.fetchone()
            return row[0] if row else None
    except Exception as exc:
        logger.error("Failed to find signal: %s", exc)
        return None
