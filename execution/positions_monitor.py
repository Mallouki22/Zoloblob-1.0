"""
Position Monitor

Surveille les positions ouvertes et applique
le Break Even et le Trailing Stop.
Version amelioree avec ATR reel depuis les donnees.
"""

import MetaTrader5 as mt5

from strategy.breakeven import BreakEvenManager
from strategy.trailing import TrailingStopManager
from mt5.client import MT5Client
from config.constants import TIMEFRAMES
from config.settings import DEFAULT_TIMEFRAME, DEFAULT_SYMBOL


class PositionMonitor:

    def __init__(self, position_manager):

        self.position_manager = position_manager
        self.client = MT5Client()
        self.client.initialize()
        self.break_even = BreakEvenManager()
        self.trailing = TrailingStopManager()
        self.symbol = DEFAULT_SYMBOL
        self.timeframe = TIMEFRAMES[DEFAULT_TIMEFRAME]

    def _get_real_atr(self, symbol):
        """Calcule l'ATR reel a partir des dernieres bougies."""
        try:
            rates = self.client.get_rates(
                symbol,
                self.timeframe,
                20
            )
            if rates is None or len(rates) < 14:
                return 0

            import pandas as pd
            import numpy as np

            df = pd.DataFrame(rates)
            df["time"] = pd.to_datetime(df["time"], unit="s")
            df = df.sort_values("time").reset_index(drop=True)

            high = df["high"].to_numpy(dtype=float)
            low = df["low"].to_numpy(dtype=float)
            close = df["close"].to_numpy(dtype=float)

            prev_close = np.roll(close, 1)
            prev_close[0] = close[0]

            tr = np.maximum(
                high - low,
                np.maximum(
                    np.abs(high - prev_close),
                    np.abs(low - prev_close)
                )
            )
            atr = np.mean(tr[-14:])
            return float(atr)
        except Exception as e:
            print(f"Erreur calcul ATR: {e}")
            return 0

    def update(self):

        positions = self.position_manager.get_positions()

        if not positions:
            return

        for position in positions:
            self.manage(position)

    def manage(self, position):

        tick = self.position_manager.client.symbol_tick(
            position.symbol
        )

        if tick is None:
            return

        current_price = (
            tick.bid
            if position.type == mt5.POSITION_TYPE_BUY
            else tick.ask
        )

        # Obtenir ATR reel
        atr = self._get_real_atr(position.symbol)
        if atr <= 0:
            atr = 10  # fallback de securite

        print("\n===== POSITION =====")
        print("Ticket :", position.ticket)
        print("Symbol :", position.symbol)
        print("Profit :", position.profit)
        print("Entry  :", position.price_open)
        print("Current:", current_price)
        print("ATR    :", round(atr, 2))
        print("SL     :", position.sl)
        print("TP     :", position.tp)

        signal = (
            "BUY"
            if position.type == mt5.POSITION_TYPE_BUY
            else "SELL"
        )

        # --- Break Even ---
        move = self.break_even.should_move(
            signal=signal,
            entry=position.price_open,
            current=current_price,
            atr=atr
        )

        if move:
            print("Break Even declenche")
            if abs(position.sl - position.price_open) < 0.00001:
                print("Break Even deja applique")
            else:
                self.position_manager.update_stop_loss(
                    ticket=position.ticket,
                    new_sl=position.price_open,
                    tp=position.tp
                )

        # --- Trailing Stop ---
        new_sl = self.trailing.calculate(
            signal=signal,
            current_price=current_price,
            atr=atr
        )

        if signal == "BUY":
            if new_sl > position.sl:
                print("Trailing Stop")
                self.position_manager.update_stop_loss(
                    ticket=position.ticket,
                    new_sl=new_sl,
                    tp=position.tp
                )
        else:
            if new_sl < position.sl:
                print("Trailing Stop")
                self.position_manager.update_stop_loss(
                    ticket=position.ticket,
                    new_sl=new_sl,
                    tp=position.tp
                )

