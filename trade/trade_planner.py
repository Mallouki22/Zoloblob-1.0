"""
Professional Trade Planner
"""

class TradePlanner:

    def __init__(
        self,
        rr1=1.0,
        rr2=2.0,
        rr3=3.0,
        atr_multiplier=1.0
    ):

        self.rr1 = rr1
        self.rr2 = rr2
        self.rr3 = rr3
        self.atr_multiplier = atr_multiplier

    def build(
        self,
        row,
        signal,
        atr_multiplier=None,
        reward_ratio=None,
    ):

        if signal == 0:
            return None

        if atr_multiplier is None:
            atr_multiplier = self.atr_multiplier

        if reward_ratio is None:

            rr1 = self.rr1
            rr2 = self.rr2
            rr3 = self.rr3

        else:

            rr1 = reward_ratio
            rr2 = reward_ratio * 2
            rr3 = reward_ratio * 3

        entry = row["close"]
        atr = row["ATR"]

        if atr <= 0:
            return None

        if signal == 1:

            sl = entry - atr * atr_multiplier

            risk = entry - sl

            tp1 = entry + risk * rr1
            tp2 = entry + risk * rr2
            tp3 = entry + risk * rr3

        else:

            sl = entry + atr * atr_multiplier

            risk = sl - entry

            tp1 = entry - risk * rr1
            tp2 = entry - risk * rr2
            tp3 = entry - risk * rr3

        return {
            "entry": entry,
            "sl": sl,
            "tp1": tp1,
            "tp2": tp2,
            "tp3": tp3,
        }