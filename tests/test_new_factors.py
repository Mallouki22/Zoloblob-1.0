"""
Test des nouveaux facteurs de decision : News / Volume / Liquidity

Valide :
    1. NewsManager.score() avec differents niveaux d'impact (sans API)
    2. VolumeScore.score() avec des DataFrames simules
    3. LiquidityManager.score() avec fallback (sans market book)
    4. StrategyScore.evaluate() integre les nouveaux facteurs

Ces tests n'appellent ni reseau ni MetaTrader : ils utilisent des fakes.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datetime import datetime, timedelta, timezone

import pandas as pd


# =====================================================================
# Fake managers (pour isoler chaque facteur)
# =====================================================================

class FakeNewsManager:
    """Simule NewsManager.score() sans appeler les APIs."""

    def __init__(self, level):
        self._level = level
        self.enabled = True

    def score(self):
        mapping = {
            "none": 1.0,
            "low": 0.6,
            "medium": 0.2,
            "high": 0.0,
            "unknown": 0.5,
        }
        score = mapping.get(self._level, 0.5)
        info = {
            "level": self._level,
            "events": [
                {
                    "time": datetime.now(timezone.utc) + timedelta(hours=1),
                    "name": "FOMC",
                    "impact": self._level,
                }
            ] if self._level != "none" else [],
            "source": "finnhub",
        }
        return score, info


class FakeLiquidityManager:
    """Simule LiquidityManager.score() sans market book."""

    def __init__(self, score, book_available=True, spread=5):
        self._score = score
        self._book = book_available
        self._spread = spread
        self.enabled = True

    def score(self, symbol, symbol_info=None):
        if self._book:
            info = {
                "total_volume": 500.0,
                "levels": 5,
                "fallback": False,
            }
        else:
            info = {
                "fallback": True,
                "spread": self._spread,
            }
        return self._score, info


class FakeVolumeManager:
    """Simule VolumeScore.score() avec un DataFrame fake."""

    def __init__(self, score):
        self._score = score
        self.enabled = True

    def score(self, df, signal):
        info = {"available": True, "score": self._score}
        return self._score, info


class FakeDXY:
    def confirm(self, signal):
        return {
            "trend": "BEAR", "change_pct": -0.2, "current": 103.0,
            "confirmed": None,
        }


class FakeSession:
    def get_session(self):
        return {"name": "london", "quality": 1.0, "open": True}


class FakeSymbolInfo:
    def __init__(self, spread=10):
        self.spread = spread


class FakePositionManager:
    def has_position(self, symbol):
        return False


def make_df(bull=True, with_volume=True):
    """Fabrique un DataFrame avec EMA + features volume."""
    if with_volume:
        df = pd.DataFrame({
            "EMA_20": [3500.0, 3510.0],
            "EMA_50": [3490.0, 3495.0],
            "close": [3510.0, 3520.0],
            "Volume_ratio": [1.2, 1.8],
            "MFI": [55.0, 62.0],
            "OBV": [1000.0, 1250.0],
            "VWAP": [3500.0, 3505.0],
        })
    else:
        df = pd.DataFrame({
            "EMA_20": [3500.0, 3510.0],
            "EMA_50": [3490.0, 3495.0],
            "close": [3510.0, 3520.0],
        })
    return df


# =====================================================================
# Module sous test (on remplace les managers par des fakes)
# =====================================================================

def build_score(fakes):
    """Construit StrategyScore avec des managers magnetise (fakes)."""
    from strategy.score import StrategyScore

    s = StrategyScore.__new__(StrategyScore)  # sans __init__ (evite MT5/API)
    s.dxy = fakes.get("dxy", FakeDXY())
    s.session = fakes.get("session", FakeSession())
    s.news = fakes.get("news", FakeNewsManager("none"))
    s.volume = fakes.get("volume", FakeVolumeManager(1.0))
    s.liquidity = fakes.get("liquidity", FakeLiquidityManager(1.0))
    s.weights = {
        "ia": 0.30, "trend": 0.15, "dxy": 0.12, "news": 0.10,
        "session": 0.08, "spread": 0.07, "risk": 0.07,
        "volume": 0.06, "liquidity": 0.05,
    }
    return s


# =====================================================================
# Tests individuels
# =====================================================================

def test_news_score_levels():
    """Le score news doit match les niveaux d'impact."""
    from strategy.news_manager import NewsManager

    # On test la logique de score() sans appeler le reseau :
    # on cree une instance et on mocke get_impact()
    nm = NewsManager()
    cases = {
        "none": 1.0,
        "low": 0.6,
        "medium": 0.2,
        "high": 0.0,
        "unknown": 0.5,
    }

    for level, expected in cases.items():
        nm.get_impact = lambda force=False, level=level: {
            "level": level, "events": [], "source": None,
        }
        score, info = nm.score()
        ok = abs(score - expected) < 1e-6
        print(f"  News {level:<8} -> score {score} "
              f"(attendu {expected}) {'OK' if ok else 'FAIL'}")
        assert ok, f"News {level}: score {score} != {expected}"

    return True


def test_volume_score_confirmation():
    """Volume confirme un BUY quand le volume monte."""
    from strategy.volume_score import VolumeScore

    vs = VolumeScore()
    df = make_df(with_volume=True)
    score_buy, info = vs.score(df, "BUY")

    print(f"  Volume BUY  -> score {score_buy} {info}")
    assert score_buy >= 0.5, "Un volume en hausse devrait confirmer un BUY"

    score_sell, _ = vs.score(df, "SELL")
    print(f"  Volume SELL -> score {score_sell}")
    assert score_sell < 0.5, "Un volume en hausse devrait penaliser un SELL"

    return True


def test_volume_score_no_data():
    """Sans colonnes volume -> neutre (0.5)."""
    from strategy.volume_score import VolumeScore

    vs = VolumeScore()
    df = make_df(with_volume=False)
    score, info = vs.score(df, "BUY")
    print(f"  Volume no-data -> score {score}")
    assert score == 0.5, "Sans donnees volume, le score devrait etre neutre 0.5"

    return True


def test_liquidity_fallback_spread():
    """Fallback liqudity via le spread : petit spread -> score haut."""
    from strategy.liquidity_manager import LiquidityManager

    lm = LiquidityManager()

    # Simule le fallback sans market book (book_supported=False)
    lm.book_supported = False

    # Petit spread -> score proche de 1.0
    lm._fallback_liquidity = lambda symbol, symbol_info: {
        "spread": 2, "tick_volume": 1000, "fallback": True,
    }
    score_small, info = lm.score("XAUUSD", FakeSymbolInfo(spread=2))
    print(f"  Liquidite spread=2  -> score {score_small:.2f}")
    assert score_small >= 0.9, "Spread faible devrait donner un score eleve"

    # Gros spread -> score faible
    lm._fallback_liquidity = lambda symbol, symbol_info: {
        "spread": 40, "tick_volume": 1000, "fallback": True,
    }
    score_big, _ = lm.score("XAUUSD", FakeSymbolInfo(spread=40))
    print(f"  Liquidite spread=40 -> score {score_big:.2f}")
    assert score_big <= 0.2, "Spread eleve devrait donner un score faible"

    return True


def test_strategy_score_integration():
    """StrategyScore.evaluate() integre les nouveaux facteurs."""
    fakes = {
        "news": FakeNewsManager("none"),
        "volume": FakeVolumeManager(0.9),
        "liquidity": FakeLiquidityManager(0.8),
        "dxy": FakeDXY(),
        "session": FakeSession(),
    }
    s = build_score(fakes)

    res = s.evaluate(
        {"signal": "BUY", "confidence": 0.85},
        make_df(),
        FakeSymbolInfo(spread=8),
        FakePositionManager(),
        "XAUUSD",
    )

    print("\n=== STRATEGY SCORE (fakes) ===")
    print(f"Score: {res['score']}/{res['threshold']} "
          f"allowed={res['allowed']}")

    for name, f in res["factors"].items():
        print(f"  {f['label']:<12} {f['value']:.2f} "
              f"x {f['weight']:.2f} = {f['contribution']:.1f}")

    # Le score devrait etre eleve avec tous les facteurs favorables
    assert res["score"] >= 70, "Tous facteurs favorables -> score >= 70"

    # Tous les nouveaux facteurs doivent etre presents
    for key in ["news", "volume", "liquidity"]:
        assert key in res["factors"], f"Facteur {key} manquant"
        assert res["factors"][key]["weight"] > 0

    return True


def test_news_block_trade():
    """Une news high impact doit pousser le score vers le bas."""
    fakes = {
        "news": FakeNewsManager("high"),
        "volume": FakeVolumeManager(1.0),
        "liquidity": FakeLiquidityManager(1.0),
        "dxy": FakeDXY(),
        "session": FakeSession(),
    }
    s = build_score(fakes)

    res = s.evaluate(
        {"signal": "BUY", "confidence": 0.99},
        make_df(),
        FakeSymbolInfo(spread=5),
        FakePositionManager(),
        "XAUUSD",
    )

    print("\n=== NEWS HIGH (avec IA forte 0.99) ===")
    print(f"Score: {res['score']} | news factor: "
          f"{res['factors']['news']['value']}")

    # Avec news high (0.0) + poids 0.10, mÃªme avec IA parfaite le score baisse
    assert res["factors"]["news"]["value"] == 0.0
    # Le score max possible avec news=0 et autres=1 :
    # 100 - (0.10*100) = 90, mais il faut rester sous le max
    assert res["score"] < 100

    return True


if __name__ == "__main__":
    print("=== TEST NEWS ===")
    test_news_score_levels()

    print("\n=== TEST VOLUME ===")
    test_volume_score_confirmation()
    test_volume_score_no_data()

    print("\n=== TEST LIQUIDITY ===")
    test_liquidity_fallback_spread()

    print("\n=== TEST INTEGRATION SCORE ===")
    test_strategy_score_integration()
    test_news_block_trade()

    print("\n\nâœ… Tous les tests News/Volume/Liquidity passent !")


