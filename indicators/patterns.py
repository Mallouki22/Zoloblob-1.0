"""
Candlestick Pattern Detection

Detecte les patterns de bougies japonaises
pour filtrer les signaux de trading.
"""


class PatternDetector:

    def __init__(self, df):
        self.df = df.copy()

    def is_doji(self, row, tolerance=0.1):
        """Doji: corps tres petit par rapport a la range."""
        body = abs(row["close"] - row["open"])
        candle_range = row["high"] - row["low"]
        if candle_range == 0:
            return False
        return body <= candle_range * tolerance

    def is_hammer(self, row):
        """Marteau: petite bougie avec longue meche basse."""
        body = abs(row["close"] - row["open"])
        lower_wick = min(row["open"], row["close"]) - row["low"]
        upper_wick = row["high"] - max(row["open"], row["close"])
        if body == 0:
            return False
        return lower_wick >= body * 2 and upper_wick <= body * 0.5

    def is_shooting_star(self, row):
        """Etoile filante: petite bougie avec longue meche haute."""
        body = abs(row["close"] - row["open"])
        upper_wick = row["high"] - max(row["open"], row["close"])
        lower_wick = min(row["open"], row["close"]) - row["low"]
        if body == 0:
            return False
        return upper_wick >= body * 2 and lower_wick <= body * 0.5

    def is_engulfing_bullish(self, i):
        """Engloutissement haussier."""
        if i < 1:
            return False
        prev = self.df.iloc[i - 1]
        curr = self.df.iloc[i]
        prev_bear = prev["close"] < prev["open"]
        curr_bull = curr["close"] > curr["open"]
        if prev_bear and curr_bull:
            if curr["close"] > prev["open"] and curr["open"] < prev["close"]:
                return True
        return False

    def is_engulfing_bearish(self, i):
        """Engloutissement baissier."""
        if i < 1:
            return False
        prev = self.df.iloc[i - 1]
        curr = self.df.iloc[i]
        prev_bull = prev["close"] > prev["open"]
        curr_bear = curr["close"] < curr["open"]
        if prev_bull and curr_bear:
            if curr["open"] > prev["close"] and curr["close"] < prev["open"]:
                return True
        return False

    def detect_all(self, i):
        """Detecte tous les patterns a l'index i."""
        row = self.df.iloc[i]
        patterns = {
            "doji": self.is_doji(row),
            "hammer": self.is_hammer(row),
            "shooting_star": self.is_shooting_star(row),
            "engulfing_bullish": self.is_engulfing_bullish(i),
            "engulfing_bearish": self.is_engulfing_bearish(i),
        }
        return patterns

    def compute_pattern_score(self, i, signal):
        """
        Calcule un score de confiance base sur les patterns.
        - signal=1 (BUY): patterns haussiers augmentent le score
        - signal=-1 (SELL): patterns baissiers augmentent le score
        Retourne un score entre -1 (tre's negatif) et 1 (tre's positif).
        """
        patterns = self.detect_all(i)
        bullish_count = 0
        bearish_count = 0

        if patterns["hammer"]:
            bullish_count += 1
        if patterns["engulfing_bullish"]:
            bullish_count += 2
        if patterns["shooting_star"]:
            bearish_count += 1
        if patterns["engulfing_bearish"]:
            bearish_count += 2

        if signal == 1:  # BUY
            return (bullish_count - bearish_count) / 3.0
        else:  # SELL
            return (bearish_count - bullish_count) / 3.0

    def add_pattern_features(self):
        """Ajoute les colonnes de patterns au DataFrame (vecteur optimise)."""
        df = self.df
        n = len(df)

        body = (df["close"] - df["open"]).abs()
        candle_range = df["high"] - df["low"]
        lower_wick = df[["open", "close"]].min(axis=1) - df["low"]
        upper_wick = df["high"] - df[["open", "close"]].max(axis=1)

        # Doji
        doji = ((candle_range > 0) & (body <= candle_range * 0.1)).astype(int)

        # Hammer
        hammer = (
            (body > 0) &
            (lower_wick >= body * 2) &
            (upper_wick <= body * 0.5)
        ).astype(int)

        # Shooting Star
        shooting_star = (
            (body > 0) &
            (upper_wick >= body * 2) &
            (lower_wick <= body * 0.5)
        ).astype(int)

        # Engulfing Bullish
        prev_close = df["close"].shift(1)
        prev_open = df["open"].shift(1)
        curr_close = df["close"]
        curr_open = df["open"]
        engulfing_bullish = (
            (prev_close < prev_open) &
            (curr_close > curr_open) &
            (curr_close > prev_open) &
            (curr_open < prev_close)
        ).fillna(0).astype(int)

        # Engulfing Bearish
        engulfing_bearish = (
            (prev_close > prev_open) &
            (curr_close < curr_open) &
            (curr_open > prev_close) &
            (curr_close < prev_open)
        ).fillna(0).astype(int)

        df["doji"] = doji
        df["hammer"] = hammer
        df["shooting_star"] = shooting_star
        df["engulfing_bullish"] = engulfing_bullish
        df["engulfing_bearish"] = engulfing_bearish

        return df

