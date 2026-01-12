import os
import asyncio
from typing import Optional
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import TimeInForce
from models import Signal
from database import save_trade, find_signal_by_data

import logging
logger = logging.getLogger(__name__)

ALPACA_API_KEY = os.getenv('ALPACA_API_KEY', '')
ALPACA_SECRET =os.getenv('ALPACA_SECRET', '')

trading_client = TradingClient(api_key=ALPACA_API_KEY, secret_key=ALPACA_SECRET, paper=True)

class TradeExecutor:
    history: list[MarketOrderRequest] = []

    def _normalize_symbol_for_alpaca(self, symbol: str) -> str:
        """Convert symbol from BTC/USD format to BTCUSD format for Alpaca API."""
        return symbol.replace("/", "")

    async def order(self, signal: Signal):
        quantity = self._calculate_quantity(signal)
        alpaca_symbol = self._normalize_symbol_for_alpaca(signal.symbol)

        market_order_data = MarketOrderRequest(
            symbol=alpaca_symbol,
            qty=quantity,
            side=signal.action,
            time_in_force=TimeInForce.GTC  # Crypto requires GTC (Good Till Cancelled)
        )

        alpaca_order_id: Optional[str] = None
        status = "submitted"
        error_message: Optional[str] = None

        try:
            # Submit order to Alpaca
            order_response = trading_client.submit_order(order_data=market_order_data)
            alpaca_order_id = str(order_response.id) if order_response else None
            status = "submitted"
            self.history.append(market_order_data)
            logger.info(f"Made a trade {signal.action} {quantity} {alpaca_symbol} (original: {signal.symbol})")
        except Exception as exc:
            status = "failed"
            error_message = str(exc)
            logger.error(f"Failed to submit trade for {alpaca_symbol}: {exc}")

        # Find the signal_id from the database
        signal_id = await find_signal_by_data(
            signal.symbol,
            str(signal.action.value),
            signal.timestamp.isoformat()
        )

        # Save trade to database
        await save_trade(
            symbol=signal.symbol,
            alpaca_symbol=alpaca_symbol,
            action=str(signal.action.value),
            quantity=quantity,
            confidence=signal.confidence,
            status=status,
            alpaca_order_id=alpaca_order_id,
            error_message=error_message,
            signal_id=signal_id
        )


    def close_all_positions(self):
        """
        Closes all open positions and cancels all open orders.
        Only use in some critical situations!
        """
        trading_client.close_all_positions(cancel_orders=True)

    def _calculate_quantity(self, signal: Signal) -> float:
        """Calculate trade quantity based on signal confidence.

        For crypto, uses fractional amounts scaled by confidence.
        Default: 0.001 BTC base amount (~ $100 at $100k/BTC)
        """
        base_amount = 0.001
        return base_amount * signal.confidence 
