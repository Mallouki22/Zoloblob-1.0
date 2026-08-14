"""
Strategy Score

Calcule un score global (0-100) pour valider un trade en combinant :
    - IA         : confiance du modele predictif
    - Trend      : tendance de l'or (EMA20 vs EMA50)
    - DXY        : confirmation macro (indice du dollar)
    - News       : filtre calendrier economique
    - Session    : session de trading ideale
    - Spread     : ecart ask/bid favorable
    - Risk       : respect des limites de risque
    - Volume     : participation du marche
    - Liquidity  : profondeur de marche

Utilisation :
    score = StrategyScore()
    result = score.evaluate(prediction, df, symbol_info, position_manager, symbol)
"""

from strategy.dxy_confirmation import DXYConfirmation
from strategy.session import SessionManager
from strategy.news_manager import NewsManager
from strategy.volume_score import VolumeScore
from strategy.liquidity_manager import LiquidityManager
from config.settings import (
    SCORE_WEIGHTS,
    SCORE_TRADE_THRESHOLD,
    MAX_SPREAD,
    NEWS_ENABLED,
    VOLUME_ENABLED,
    LIQUIDITY_ENABLED,
)


class StrategyScore:

    def __init__(self):
        self.dxy = DXYConfirmation()
        self.session = SessionManager()
        self.news = NewsManager()
        self.volume = VolumeScore()
        self.liquidity = LiquidityManager()
        self.weights = SCORE_WEIGHTS

    # ----------------------------------------------------------------------
    # Score par facteur (chacun renvoie 0.0 -> 1.0)
    # ----------------------------------------------------------------------

    def score_ia(self, confidence):
        """
        Confiance IA -> score 0.0 a 1.0 (courbe non-lineaire agressive).

        L'IA est le facteur dominant du score global. Une confiance elevee
        doit peser fortement des qu'elle depasse 0.80 :
            0.70 -> 0.00
            0.75 -> 0.15
            0.80 -> 0.40
            0.85 -> 0.60
            0.90 -> 0.80
            0.95 -> 0.90
            1.00 -> 1.00
        """
        if confidence <= 0.70:
            return 0.0
        if confidence >= 1.0:
            return 1.0

        # Points de controle (confiance, score)
        points = [
            (0.70, 0.00),
            (0.75, 0.15),
            (0.80, 0.40),
            (0.85, 0.60),
            (0.90, 0.80),
            (0.95, 0.90),
            (1.00, 1.00),
        ]

        # Interpolation lineaire par morceaux entre les points
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if x0 <= confidence < x1:
                t = (confidence - x0) / (x1 - x0)
                return y0 + t * (y1 - y0)

        # Fallback lineaire (devrait etre inatteignable)
        return (confidence - 0.70) / 0.30

    def score_trend(self, signal, df):
        """Tendance Gold : le signal doit etre aligne avec les EMA."""
        if df is None or len(df) < 2:
            return 0.5  # pas de donnee => neutre

        ema20 = float(df["EMA_20"].iloc[-1])
        ema50 = float(df["EMA_50"].iloc[-1])
        close = float(df["close"].iloc[-1])

        bull_trend = (ema20 > ema50) and (close > ema20)
        bear_trend = (ema20 < ema50) and (close < ema20)

        if signal == "BUY" and bull_trend:
            return 1.0
        if signal == "SELL" and bear_trend:
            return 1.0
        if signal == "BUY" and (ema20 > ema50):
            return 0.5
        if signal == "SELL" and (ema20 < ema50):
            return 0.5
        return 0.0

    def score_dxy(self, signal):
        """DXY : correlation inverse avec l'or."""
        info = self.dxy.confirm(signal)
        confirmed = info["confirmed"]

        if confirmed is True:
            return 1.0
        if confirmed is False:
            return 0.0
        return 0.5

    def score_session(self):
        """Session : qualite de la session en cours."""
        info = self.session.get_session()
        return info["quality"]

    def score_spread(self, spread):
        """Spread : plus le spread est faible, meilleur est le score."""
        if spread <= 0:
            return 0.0
        if spread >= MAX_SPREAD:
            return 0.0
        # Spread faible -> score eleve
        return 1.0 - (spread / MAX_SPREAD)

    def score_risk(self, position_manager, symbol):
        """Risk : pas de position ouverte + pas de limite atteinte."""
        if position_manager is None:
            return 1.0

        # Deja en position -> mauvais
        if position_manager.has_position(symbol):
            return 0.0

        return 1.0

    def score_news(self):
        """News : aucun impact a venir = 1.0, impact haut = 0.0."""
        if not NEWS_ENABLED:
            return 1.0
        score, _ = self.news.score()
        return score

    def score_volume(self, signal, df):
        """Volume : participation du marche confirme le signal."""
        if not VOLUME_ENABLED:
            return 1.0
        score, _ = self.volume.score(df, signal)
        return score

    def score_liquidity(self, symbol, symbol_info=None):
        """Liquidity : profondeur de marche / spread favorable."""
        if not LIQUIDITY_ENABLED:
            return 1.0
        score, _ = self.liquidity.score(symbol, symbol_info)
        return score

    # ----------------------------------------------------------------------
    # Evaluation globale
    # ----------------------------------------------------------------------

    def evaluate(self, prediction, df, symbol_info, position_manager, symbol):
        """
        Calcule le score global pour un trade.

        Retourne:
            dict {
                "score": float 0-100,
                "threshold": int,
                "allowed": bool,
                "factors": { nom: {"score":0-1, "weight":0-1, "contribution":0-100} },
                "dxy": dict infos DXY,
                "session": dict infos session,
                "news": dict infos news,
                "volume": dict infos volume,
                "liquidity": dict infos liquidite,
            }
        """
        signal = prediction["signal"]
        confidence = prediction["confidence"]

        # --- Recuperation des infos news/liquidity/volume pour affichage ---
        news_info = {"level": "unknown", "events": [], "source": None}
        liquidity_info = {"available": False}
        volume_info = {"available": False}

        if NEWS_ENABLED:
            try:
                _, news_info = self.news.score()
            except Exception:
                news_info = {"level": "unknown", "events": [], "source": None}

        if LIQUIDITY_ENABLED:
            try:
                _, liquidity_info = self.liquidity.score(symbol, symbol_info)
            except Exception:
                liquidity_info = {"fallback": True, "available": False}

        if VOLUME_ENABLED:
            try:
                _, volume_info = self.volume.score(df, signal)
            except Exception:
                volume_info = {"available": False}

        # 1. Facteurs
        factors = {
            "ia": {
                "value": self.score_ia(confidence),
                "weight": self.weights["ia"],
                "label": "IA",
            },
            "trend": {
                "value": self.score_trend(signal, df),
                "weight": self.weights["trend"],
                "label": "Trend Gold",
            },
            "dxy": {
                "value": self.score_dxy(signal),
                "weight": self.weights["dxy"],
                "label": "DXY",
            },
            "news": {
                "value": self.score_news(),
                "weight": self.weights["news"],
                "label": "News",
            },
            "session": {
                "value": self.score_session(),
                "weight": self.weights["session"],
                "label": "Session",
            },
            "spread": {
                "value": self.score_spread(symbol_info.spread),
                "weight": self.weights["spread"],
                "label": "Spread",
            },
            "risk": {
                "value": self.score_risk(position_manager, symbol),
                "weight": self.weights["risk"],
                "label": "Risk",
            },
            "volume": {
                "value": self.score_volume(signal, df),
                "weight": self.weights["volume"],
                "label": "Volume",
            },
            "liquidity": {
                "value": self.score_liquidity(symbol, symbol_info),
                "weight": self.weights["liquidity"],
                "label": "Liquidity",
            },
        }

        # 2. Score pondere
        score = 0.0
        for name, f in factors.items():
            contrib = f["value"] * f["weight"] * 100
            f["contribution"] = round(contrib, 1)
            score += contrib

        score = round(score, 1)

        return {
            "score": score,
            "threshold": SCORE_TRADE_THRESHOLD,
            "allowed": score >= SCORE_TRADE_THRESHOLD,
            "factors": factors,
            "dxy": self.dxy.confirm(signal),
            "session": self.session.get_session(),
            "news": news_info,
            "volume": volume_info,
            "liquidity": liquidity_info,
        }

    def show(self, result):
        """Affiche le detail du score."""
        print("\n===== STRATEGY SCORE =====")
        print(f"Score : {result['score']}/{result['threshold']} "
              f"{'>=' if result['allowed'] else '<'} threshold -> "
              f"{'AUTORISE' if result['allowed'] else 'REFUSE'}")

        print("\nFacteurs :")
        for name, f in result["factors"].items():
            bar = "#" * int(f["value"] * 10)
            spaces = " " * (10 - len(bar))
            print(f"  {f['label']:<12} "
                  f"[{bar}{spaces}] "
                  f"{f['value']:.2f} x {f['weight']:.2f} "
                  f"= {f['contribution']:.1f} pts")

        s = result["session"]
        print(f"\nSession : {s['name']} "
              f"(qualite {s['quality']:.2f})")

        d = result["dxy"]
        print(f"DXY     : {d['trend']} "
              f"({d['change_pct']}%) "
              f"-> confirm={d['confirmed']}")

        n = result["news"]
        if n.get("level") and n["level"] != "unknown":
            print(f"News    : {n['level']} impact "
                  f"({len(n.get('events', []))} evenements, "
                  f"source {n.get('source')})")

        v = result["volume"]
        if v.get("available"):
            print(f"Volume  : {v.get('volume_ratio', '?')} ratio, "
                  f"MFI {v.get('mfi', '?')}")

        lq = result["liquidity"]
        if lq.get("fallback"):
            print(f"Liquid  : fallback "
                  f"(spread {lq.get('spread', '?')})")
        elif lq.get("total_volume") is not None:
            print(f"Liquid  : book vol={lq.get('total_volume')} "
                  f"(levels {lq.get('levels', 0)})")

