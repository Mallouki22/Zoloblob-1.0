"""
Backtest Metrics
"""


class BacktestMetrics:

    def __init__(self, trades):

        self.trades = trades

    def total_trades(self):

        return len(self.trades)

    def wins(self):

        return len(
            self.trades[
                self.trades["result"] == "WIN"
            ]
        )

    def losses(self):

        return len(
            self.trades[
                self.trades["result"] == "LOSS"
            ]
        )

    def win_rate(self):

        if len(self.trades) == 0:
            return 0

        return (
            self.wins()
            / len(self.trades)
            * 100
        )

    def total_profit(self):

        return self.trades["profit"].sum()

    def average_profit(self):

        if len(self.trades) == 0:
            return 0

        return self.trades["profit"].mean()