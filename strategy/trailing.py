"""
Trailing Stop Manager
"""


class TrailingStopManager:

    def calculate(
        self,
        signal,
        current_price,
        atr
    ):

        distance = atr

        if signal == "BUY":

            return current_price - distance

        return current_price + distance