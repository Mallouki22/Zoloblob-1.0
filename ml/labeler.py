"""
Trading Label Generator
Version professionnelle amelioree
"""


class LabelGenerator:

    def __init__(
        self,
        df,
        lookahead=30,
        atr_multiplier=1.5,
        reward_ratio=2.0,
        setup_min_score=0
    ):

        self.df = df.copy()

        self.lookahead = lookahead
        self.atr_multiplier = atr_multiplier
        self.reward_ratio = reward_ratio
        self.setup_min_score = setup_min_score

    def generate(self):

        self.df["target"] = 0

        has_setup_score = "setup_score" in self.df.columns

        for i in range(len(self.df) - self.lookahead):

            entry = self.df.loc[i, "close"]
            atr = self.df.loc[i, "ATR"]

            if atr <= 0:
                continue

            # Filtre qualite du setup (si la colonne existe)
            if has_setup_score:
                setup_score = self.df.loc[i, "setup_score"]
                if setup_score < self.setup_min_score:
                    self.df.loc[i, "target"] = 0
                    continue

            future = self.df.iloc[
                i + 1:
                i + self.lookahead + 1
            ]

            # Mouvement maximal futur
            future_high = future["high"].max()
            future_low = future["low"].min()

            up_move = future_high - entry
            down_move = entry - future_low

            # Pas assez de volatilite -> WAIT
            minimum_move = atr * 2.5

            if (
                up_move < minimum_move and
                down_move < minimum_move
            ):
                self.df.loc[i, "target"] = 0
                continue

            buy_sl = entry - atr * self.atr_multiplier
            buy_tp = entry + atr * self.atr_multiplier * self.reward_ratio

            sell_sl = entry + atr * self.atr_multiplier
            sell_tp = entry - atr * self.atr_multiplier * self.reward_ratio

            label = 0

            for _, candle in future.iterrows():

                high = candle["high"]
                low = candle["low"]

                # BUY gagne
                if high >= buy_tp:
                    label = 1
                    break

                # SELL gagne
                if low <= sell_tp:
                    label = -1
                    break

                # Les deux scenarios deviennent invalides
                if low <= buy_sl and high >= sell_sl:
                    label = 0
                    break

                # BUY invalide
                if low <= buy_sl:
                    buy_tp = float("inf")

                # SELL invalide
                if high >= sell_sl:
                    sell_tp = -float("inf")

            self.df.loc[i, "target"] = label

        self.df = (
            self.df
            .iloc[:-self.lookahead]
            .reset_index(drop=True)
        )

        return self.df
