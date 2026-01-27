import os
from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
import logging

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def save_article(
    headline: str,
    summary: Optional[str] = None,
    text: Optional[str] = None,
    url: Optional[str] = None,
    source: Optional[str] = None,
    symbols: Optional[List[str]] = None,
    published_at: Optional[datetime] = None,
) -> Optional[int]:
    """Save an article to the database and return its ID."""
    try:
        async with async_session_factory() as session:
            # Check if article with this URL already exists
            if url:
                result = await session.execute(
                    text("SELECT id FROM articles WHERE url = :url"),  # type: ignore
                    {"url": url},
                )
                existing = result.fetchone()
                if existing:
                    logger.debug(
                        "Article with URL %s already exists (id=%s)", url, existing[0]
                    )
                    return existing[0]

            # Insert new article
            result = await session.execute(
                text("""
                    INSERT INTO articles (headline, summary, text, url, source, symbols, published_at)
                    VALUES (:headline, :summary, :text, :url, :source, :symbols, :published_at)
                    RETURNING id
                """),  # type: ignore
                {
                    "headline": headline,
                    "summary": summary,
                    "text": text,
                    "url": url,
                    "source": source,
                    "symbols": symbols or [],
                    "published_at": published_at,
                },
            )
            await session.commit()
            article_id = result.fetchone()[0]
            logger.info("Saved article id=%s: %s", article_id, headline[:80])
            return article_id
    except Exception as exc:
        logger.error("Failed to save article: %s", exc)
        return None


async def save_signal(
    symbol: str,
    action: str,
    confidence: float,
    timestamp: datetime,
    sentiment: Optional[str] = None,
    sentiment_score: Optional[float] = None,
    headline: Optional[str] = None,
    summary: Optional[str] = None,
    url: Optional[str] = None,
    source: Optional[str] = None,
    source_type: Optional[str] = None,
    article_id: Optional[int] = None,
) -> Optional[int]:
    """Save a trading signal to the database and return its ID."""
    try:
        async with async_session_factory() as session:
            result = await session.execute(
                text("""
                    INSERT INTO signals (
                        symbol, action, confidence, timestamp,
                        sentiment, sentiment_score, headline, summary, url,
                        source, source_type, article_id
                    )
                    VALUES (
                        :symbol, :action, :confidence, :timestamp,
                        :sentiment, :sentiment_score, :headline, :summary, :url,
                        :source, :source_type, :article_id
                    )
                    RETURNING id
                """),
                {
                    "symbol": symbol,
                    "action": action,
                    "confidence": confidence,
                    "timestamp": timestamp,
                    "sentiment": sentiment,
                    "sentiment_score": sentiment_score,
                    "headline": headline,
                    "summary": summary,
                    "url": url,
                    "source": source,
                    "source_type": source_type,
                    "article_id": article_id,
                },
            )
            await session.commit()
            signal_id = result.fetchone()[0]
            logger.info(
                "Saved signal id=%s: %s %s confidence=%.2f",
                signal_id,
                symbol,
                action,
                confidence,
            )
            return signal_id
    except Exception as exc:
        logger.error("Failed to save signal: %s", exc)
        return None
