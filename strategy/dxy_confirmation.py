"""
DXY Confirmation (proxy synthetique)

Le Dollar Index (USDX) est utilise comme filtre macro pour le trading sur l'or.

Le broker ne fournit pas de symbole DXY reel. On construit donc un proxy
DXY a partir des paires majeures (EURUSD, USDJPY, GBPUSD, USDCHF) en
utilisant une moyenne geometrique ponderee, comme le vrai U.S. Dollar Index.

Correlation inverse classique :
    Dollar fort   (DXY BULL) -> l'or baisse  -> confirme un SELL, refuse un BUY
    Dollar faible (DXY BEAR) -> l'or monte   -> confirme un BUY,  refuse un SELL
    DXY NEUTRAL    -> pas d'avis macro, n'empeche pas le trade

Le contexte DXY est affiche dans le flux de validation du TradeExecutor.
"""

import pandas as pd

from mt5.client import MT5Client
from config.constants import TIMEFRAMES
from config.settings import (
    DXY_SYMBOL,
    DXY_TIMEFRAME,
    DXY_LOOKBACK,
    DXY_THRESHOLD_PCT,
    DXY_PAIRS,
    DXY_PAIR_WEIGHTS,
    DXY_BASE,
)


class DXYConfirmation:

    def __init__(self):
        self.client = MT5Client()
        self.client.initialize()
        self.symbol = DXY_SYMBOL
        self.timeframe = TIMEFRAMES[DXY_TIMEFRAME]
        self.pairs = DXY_PAIRS
        self.weights = DXY_PAIR_WEIGHTS
        self.base = DXY_BASE

    def _resolve_pair(self, pair):
        """Resout le symbole reel chez le broker (ex: EURUSD-STD)."""
        try:
            return self.client.find_symbol(pair)
        except Exception:
            return pair

    def _get_pair_rates(self, pair, bars):
        """Recupere les bougies close d'une paire depuis MT5."""
        symbol = self._resolve_pair(pair)
        try:
            rates = self.client.get_rates(
                symbol,
                self.timeframe,
                bars
            )
        except Exception:
            return None

        if rates is None or len(rates) == 0:
            return None

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df = df.sort_values("time").reset_index(drop=True)
        return df

    def _build_series(self, bars):
        """
        Construit une serie temporelle DXY synthetique.

        Pour chaque barre temporelle, on calcule le DXY a partir des
        prix de cl&ocirc;ture des 4 paires majeures (alignees sur le temps).

        Formule (moyenne geometrique ponderee) :
            DXY = DXY_BASE
                * EURUSD^(-0.576)
                * USDJPY^(0.136)
                * GBPUSD^(-0.119)
                * USDCHF^(0.036)

        Retourne une liste de tuples (time, dxy) ou None si insuffisant.
        """
        frames = {}
        for pair in self.pairs:
            df = self._get_pair_rates(pair, bars)
            if df is None or len(df) < 2:
                return None
            frames[pair] = df[["time", "close"]].rename(
                columns={"close": f"close_{pair}"}
            )

        # Merge successif sur le temps (inner join sur les 4 series)
        merged = frames[self.pairs[0]]
        for pair in self.pairs[1:]:
            merged = pd.merge(
                merged,
                frames[pair],
                on="time",
                how="inner",
            )

        if len(merged) < 2:
            return None

        # Calcul du DXY pour chaque barre
        series = []
        for idx, row in merged.iterrows():
            try:
                dxy = self.base
                for pair in self.pairs:
                    px = float(row[f"close_{pair}"])
                    if px <= 0:
                        dxy = None
                        break
                    dxy *= px ** self.weights[pair]
                if dxy is not None:
                    series.append((row["time"], dxy))
            except Exception:
                continue

        return series

    def get_trend(self, bars=None):
        """
        Determine la tendance du DXY synthetique sur les dernieres bougies.

        Retourne un dict avec:
            trend      : "BULL" | "BEAR" | "NEUTRAL"
            change_pct : variation en % sur la fenetre
            current    : dernier prix DXY
            bars       : nombre de bougies analysees
        """
        if bars is None:
            bars = DXY_LOOKBACK

        series = self._build_series(bars)

        if not series or len(series) < 2:
            return {
                "trend": "NEUTRAL",
                "change_pct": 0.0,
                "current": 0.0,
                "bars": 0,
            }

        current = series[-1][1]
        previous = series[0][1]

        if previous == 0:
            return {
                "trend": "NEUTRAL",
                "change_pct": 0.0,
                "current": current,
                "bars": len(series),
            }

        change_pct = ((current - previous) / previous) * 100.0

        if change_pct >= DXY_THRESHOLD_PCT:
            trend = "BULL"
        elif change_pct <= -DXY_THRESHOLD_PCT:
            trend = "BEAR"
        else:
            trend = "NEUTRAL"

        return {
            "trend": trend,
            "change_pct": round(change_pct, 3),
            "current": round(current, 3),
            "bars": len(series),
        }

    def confirm(self, signal):
        """
        Confirme ou refuse un signal XAUUSD en fonction du DXY.

        signal : "BUY" | "SELL" | "WAIT"

        Retourne:
            confirmed : True (confirme), False (refuse), None (pas d'avis)
            + toutes les infos de tendance
        """
        info = self.get_trend()
        trend = info["trend"]
        info["signal"] = signal
        info["symbol"] = self.symbol

        if signal == "WAIT" or trend == "NEUTRAL":
            info["confirmed"] = None
        elif signal == "BUY":
            info["confirmed"] = (trend == "BEAR")
        elif signal == "SELL":
            info["confirmed"] = (trend == "BULL")
        else:
            info["confirmed"] = None

        return info
