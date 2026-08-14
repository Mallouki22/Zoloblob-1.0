"""
Trading Statistics

Statistiques avancees avec Sharpe Ratio, Drawdown, Profit Factor.
"""

import numpy as np


class TradingStatistics:

    def __init__(self):

        self.predictions = 0
        self.buy = 0
        self.sell = 0
        self.wait = 0
        self.executed = 0
        self.refused = 0
        self.trade_results = []  # liste des profits/pertes
        self.equity_curve = []   # suivi du solde

    def add_prediction(self, signal):

        self.predictions += 1

        if signal == "BUY":
            self.buy += 1
        elif signal == "SELL":
            self.sell += 1
        else:
            self.wait += 1

    def add_trade(self, profit=None):

        self.executed += 1
        if profit is not None:
            self.trade_results.append(profit)

    def add_refused(self):

        self.refused += 1

    def add_equity(self, equity):

        self.equity_curve.append(equity)

    @property
    def win_rate(self):
        if not self.trade_results:
            return 0.0
        wins = sum(1 for r in self.trade_results if r > 0)
        return wins / len(self.trade_results) * 100

    @property
    def profit_factor(self):
        if not self.trade_results:
            return 0.0
        gross_profit = sum(r for r in self.trade_results if r > 0)
        gross_loss = abs(sum(r for r in self.trade_results if r < 0))
        if gross_loss == 0:
            return float("inf")
        return gross_profit / gross_loss

    @property
    def sharpe_ratio(self, risk_free_rate=0.0):
        if len(self.trade_results) < 2:
            return 0.0
        returns = np.array(self.trade_results)
        excess_returns = returns - risk_free_rate
        if np.std(excess_returns) == 0:
            return 0.0
        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)

    @property
    def max_drawdown(self):
        if not self.equity_curve:
            return 0.0
        peak = self.equity_curve[0]
        max_dd = 0.0
        for value in self.equity_curve:
            if value > peak:
                peak = value
            dd = (peak - value) / peak
            if dd > max_dd:
                max_dd = dd
        return max_dd * 100

    @property
    def avg_profit(self):
        if not self.trade_results:
            return 0.0
        return np.mean(self.trade_results)

    @property
    def total_profit(self):
        return sum(self.trade_results) if self.trade_results else 0.0

    def show(self):
        print("\n========== STATISTICS ==========")
        print("Predictions :", self.predictions)
        print("BUY         :", self.buy)
        print("SELL        :", self.sell)
        print("WAIT        :", self.wait)
        print("Executed    :", self.executed)
        print("Refused     :", self.refused)
        if self.trade_results:
            print(f"Win Rate    : {self.win_rate:.2f}%")
            print(f"Profit Factor: {self.profit_factor:.2f}")
            print(f"Sharpe Ratio: {self.sharpe_ratio:.2f}")
            print(f"Avg Profit  : {self.avg_profit:.2f}")
            print(f"Total Profit: {self.total_profit:.2f}")
        if self.equity_curve:
            print(f"Max DD      : {self.max_drawdown:.2f}%")
        print("================================")

