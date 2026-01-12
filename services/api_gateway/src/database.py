import os
from typing import Any, Dict, List
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://admin:admin@db:5432/trading_db")

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_signals_from_db(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """Fetch signals from the database."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    SELECT
                        id, symbol, action, confidence, timestamp,
                        sentiment, sentiment_score, headline, summary, url,
                        source, source_type, article_id, created_at
                    FROM signals
                    ORDER BY timestamp DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": limit, "offset": offset}
            )
            rows = result.fetchall()
            return [
                {
                    "id": row[0],
                    "symbol": row[1],
                    "action": row[2],
                    "confidence": float(row[3]),
                    "timestamp": row[4].isoformat() if row[4] else None,
                    "sentiment": row[5],
                    "sentiment_score": float(row[6]) if row[6] else None,
                    "headline": row[7],
                    "summary": row[8],
                    "url": row[9],
                    "source": row[10],
                    "source_type": row[11],
                    "article_id": row[12],
                    "created_at": row[13].isoformat() if row[13] else None,
                }
                for row in rows
            ]
    except Exception as exc:
        logger.error("Failed to fetch signals from database: %s", exc)
        return []


async def get_trades_from_db(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """Fetch trades from the database."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    SELECT
                        id, signal_id, symbol, alpaca_symbol, action,
                        quantity, confidence, status, alpaca_order_id,
                        error_message, executed_at, created_at
                    FROM trades
                    ORDER BY executed_at DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": limit, "offset": offset}
            )
            rows = result.fetchall()
            return [
                {
                    "id": row[0],
                    "signal_id": row[1],
                    "symbol": row[2],
                    "alpaca_symbol": row[3],
                    "action": row[4],
                    "quantity": float(row[5]),
                    "confidence": float(row[6]),
                    "status": row[7],
                    "alpaca_order_id": row[8],
                    "error_message": row[9],
                    "executed_at": row[10].isoformat() if row[10] else None,
                    "created_at": row[11].isoformat() if row[11] else None,
                }
                for row in rows
            ]
    except Exception as exc:
        logger.error("Failed to fetch trades from database: %s", exc)
        return []


async def get_articles_from_db(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """Fetch articles from the database."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    SELECT
                        id, headline, summary, text, url, source,
                        symbols, published_at, created_at
                    FROM articles
                    ORDER BY created_at DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": limit, "offset": offset}
            )
            rows = result.fetchall()
            return [
                {
                    "id": row[0],
                    "headline": row[1],
                    "summary": row[2],
                    "text": row[3],
                    "url": row[4],
                    "source": row[5],
                    "symbols": row[6] if row[6] else [],
                    "published_at": row[7].isoformat() if row[7] else None,
                    "created_at": row[8].isoformat() if row[8] else None,
                }
                for row in rows
            ]
    except Exception as exc:
        logger.error("Failed to fetch articles from database: %s", exc)
        return []


async def get_signal_stats() -> Dict[str, Any]:
    """Get statistics about signals."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    SELECT
                        COUNT(*) as total,
                        COUNT(CASE WHEN action = 'buy' THEN 1 END) as buy_count,
                        COUNT(CASE WHEN action = 'sell' THEN 1 END) as sell_count,
                        AVG(confidence) as avg_confidence
                    FROM signals
                """)
            )
            row = result.fetchone()
            return {
                "total": row[0],
                "buy_count": row[1],
                "sell_count": row[2],
                "avg_confidence": float(row[3]) if row[3] else 0.0,
            }
    except Exception as exc:
        logger.error("Failed to fetch signal stats: %s", exc)
        return {"total": 0, "buy_count": 0, "sell_count": 0, "avg_confidence": 0.0}


async def get_trade_stats() -> Dict[str, Any]:
    """Get statistics about trades."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    SELECT
                        COUNT(*) as total,
                        COUNT(CASE WHEN status = 'submitted' THEN 1 END) as submitted_count,
                        COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed_count,
                        SUM(quantity) as total_quantity
                    FROM trades
                """)
            )
            row = result.fetchone()
            return {
                "total": row[0],
                "submitted": row[1],
                "failed": row[2],
                "total_quantity": float(row[3]) if row[3] else 0.0,
            }
    except Exception as exc:
        logger.error("Failed to fetch trade stats: %s", exc)
        return {"total": 0, "submitted": 0, "failed": 0, "total_quantity": 0.0}
