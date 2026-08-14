"""
Backtesting Engine
"""

import pandas as pd
from backtest.report import BacktestReport
from trade.trade_planner import TradePlanner
from trade.position import Position
from trade.position_manager import PositionManager
from ml.filters import SignalFilter
from risk.risk_manager import RiskManager
from trade.money_manager import MoneyManager

class BacktestEngine:

    def __init__(
        self,
        df,
        predictions,
        confidence,
        capital=160,
        risk=0.01,
        atr_multiplier=1.5,
        reward_ratio=2,
        lookahead=20,
        confidence_threshold=0.35,
        max_buy_positions=3,
        max_sell_positions=3,
    ):

        self.df = df.copy()

        self.predictions = predictions

        self.capital = capital

        self.initial_capital = capital

        self.risk = risk

        self.atr_multiplier = atr_multiplier
        self.trade_planner = TradePlanner()
        self.reward_ratio = reward_ratio
        self.lookahead = lookahead
        self.trades = []
        self.balance_history = [capital]
        self.wins = 0
        self.losses = 0
        self.position_manager = PositionManager()
        self.filter = SignalFilter()
        self.confidence = confidence
        self.confidence_threshold = confidence_threshold

        self.max_buy_positions = max_buy_positions
        self.max_sell_positions = max_sell_positions
        self.risk_manager = RiskManager(
            risk
        )
        self.money_manager = MoneyManager()

    def run(self):

        i = 0

        while i < len(self.df):

            signal = self.predictions[i]

            if signal == 2:
                self.create_position(i, "BUY")

            elif signal == 0:
                self.create_position(i, "SELL")

            self.update_positions(i)

            i += 1
        self.update_positions(len(self.df) - 1)
        print(
            "\nPositions restantes :",
            len(self.position_manager.active())
        )
        return self.results()


    def create_position(self, i, direction):

        row = self.df.iloc[i]
        if self.confidence[i] < self.confidence_threshold:
            return
        signal = 1 if direction == "BUY" else -1

        if not self.filter.validate(row, signal):
            return

        plan = self.trade_planner.build(
            row=row,
            signal=signal,
            atr_multiplier=self.atr_multiplier,
            reward_ratio=self.reward_ratio,
        )

        if direction == "BUY":

            if (
                len(self.position_manager.buy_positions())
                >= self.max_buy_positions
            ):
                return

        else:
            if (
                len(self.position_manager.sell_positions())
                >= self.max_sell_positions
            ):
                return
        if plan is None:
            return
        if plan["entry"] == plan["sl"]:
            return

        lot = self.money_manager.compute_lot(
            capital=self.capital,
            risk_percent=self.risk,
            entry=plan["entry"],
            stop=plan["sl"]
        )
        if lot <= 0:
            return
        position = Position(
            direction=direction,
            entry=plan["entry"],
            sl=plan["sl"],
            tp1=plan["tp1"],
            tp2=plan["tp2"],
            tp3=plan["tp3"],
            risk=self.risk_manager.compute_risk(
                self.capital
            ),
            lot=lot,       
        )

        self.position_manager.add(position)
        print(
            f"OPEN {direction} | "
            f"Entry={position.entry:.2f} "
            f"SL={position.sl:.2f} "
            f"Lot={position.lot:.2f}"
        )

        print(
            "Active positions :",
            len(self.position_manager.active())
        )


    def update_positions(self, candle_index):

        candle = self.df.iloc[candle_index]

        high = candle["high"]
        low = candle["low"]

        for position in self.position_manager.active():

            if position.closed:
                continue

            result = None

            if position.direction == "BUY":

                if position.stage == 0:

                    if low <= position.sl:
                        result = "LOSS"

                    elif high >= position.tp1:
                        position.stage = 1
                        position.sl = position.entry

                elif position.stage == 1:

                    if low <= position.sl:
                        result = "TP1"

                    elif high >= position.tp2:
                        position.stage = 2
                        position.sl = position.tp1

                elif position.stage == 2:

                    if low <= position.sl:
                        result = "TP2"

                    elif high >= position.tp3:
                        result = "WIN"

            else:

                if position.stage == 0:

                    if high >= position.sl:
                        result = "LOSS"

                    elif low <= position.tp1:
                        position.stage = 1
                        position.sl = position.entry

                elif position.stage == 1:

                    if high >= position.sl:
                        result = "TP1"

                    elif low <= position.tp2:
                        position.stage = 2
                        position.sl = position.tp1

                elif position.stage == 2:

                    if high >= position.sl:
                        result = "TP2"

                    elif low <= position.tp3:
                        result = "WIN"

            if result is None:
                continue

            risk = position.risk

            # Calcul du profit base sur la distance en prix et le lot
            # Pour XAUUSD : profit = distance_en_prix * lot * 100 (contrat_size)
            entry = position.entry
            lot = position.lot
            contract_size = 100

            if result == "LOSS":
                # SL hit : perte = distance SL * lot * contract_size
                sl_distance = abs(entry - position.sl)
                profit = -sl_distance * lot * contract_size
                self.losses += 1

            elif result == "TP1":
                tp_distance = abs(position.tp1 - entry)
                profit = tp_distance * lot * contract_size * position.volume1
                position.closed_tp1 = True
                self.wins += 1

            elif result == "TP2":
                # Profit: TP1 deja acquis (volume1) + TP2 (volume2)
                tp1_distance = abs(position.tp1 - entry)
                tp2_distance = abs(position.tp2 - entry)
                profit = (tp1_distance * lot * contract_size * position.volume1
                         + tp2_distance * lot * contract_size * position.volume2)
                position.closed_tp2 = True
                self.wins += 1

            else:  # WIN (TP3)
                tp1_distance = abs(position.tp1 - entry)
                tp2_distance = abs(position.tp2 - entry)
                tp3_distance = abs(position.tp3 - entry)
                profit = (tp1_distance * lot * contract_size * position.volume1
                         + tp2_distance * lot * contract_size * position.volume2
                         + tp3_distance * lot * contract_size * position.volume3)
                position.closed_tp3 = True
                self.wins += 1

            print(
                f"CLOSE {position.direction} "
                f"{result} "
                f"Profit={profit:.2f}"
            )
            self.capital = self.risk_manager.update_after_trade(
                self.capital,
                profit
            )
            self.balance_history.append(
                self.capital
            )

            self.trades.append(
                {
                    "direction": position.direction,
                    "entry": position.entry,
                    "stop": position.sl,
                    "tp1": position.tp1,
                    "tp2": position.tp2,
                    "tp3": position.tp3,
                    "result": result,
                    "profit": profit,
                    "balance": self.capital,
                    "risk": risk,
                }
            )

            position.closed = True
        self.position_manager.remove_closed()

    def results(self):

        df = pd.DataFrame(
            self.trades
        )
        print(
            "Trades enregistrés :",
            len(df)
        )
        if df.empty:
            print("Aucun trade.")
            return df

        print("\n===== BACKTEST =====")


        print(
            "Trades :",
            len(df)
        )


        print(
            "Wins :",
            self.wins
        )


        print(
            "Losses :",
            self.losses
        )


        if len(df):

            win_rate = (
                self.wins /
                len(df)
                * 100
            )


            print(
                f"Win rate : {win_rate:.2f}%"
            )


        print(
            f"Capital final : {self.capital:.2f}$"
        )
        report = BacktestReport(
            trades=df,
            initial_capital=self.initial_capital,
            final_capital=self.capital
        )

        report.print()

        return df
