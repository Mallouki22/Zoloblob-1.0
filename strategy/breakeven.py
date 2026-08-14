"""
Break Even Manager
"""


class BreakEvenManager:

    def should_move(
        self,
        signal,
        entry,
        current,
        atr
    ):

        trigger = atr

        if signal == "BUY":

            return current >= entry + trigger

        return current <= entry - trigger