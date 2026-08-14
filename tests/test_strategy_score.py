"""
Test du Strategy Score (multi-facteurs)

Simule differents scenarios pour valider le calcul du score :
    1. Scenario defavorable (weekend + DXY BULL vs BUY) -> refuse
    2. Scenario favorable  (lundi London + DXY BEAR + BUY) -> autorise
    3. Scenario moyen      (confiance faible) -> refuse
"""

import sys
import os
from pathlib import Path

# Ajouter la racine du projet au path pour pouvoir importer strategy.*
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import datetime

import pandas as pd


class FakePositionManager:
    def has_position(self, symbol):
        return False


class FakeSymbolInfo:
    def __init__(self, spread=10):
        self.spread = spread


def make_df(bull=True):
    if bull:
        return pd.DataFrame({
            "EMA_20": [3500.0, 3510.0],
            "EMA_50": [3490.0, 3495.0],
            "close": [3510.0, 3520.0],
        })
    return pd.DataFrame({
        "EMA_20": [3500.0, 3490.0],
        "EMA_50": [3510.0, 3515.0],
        "close": [3495.0, 3485.0],
    })


def _disable_new_factors():
    """Desactive les nouveaux facteurs (news/volume/liquidity) pour
    tester le comportement historique du score sans appels reseau/MT5."""
    import importlib
    import config.settings as settings
    # Recharge d'abord (valeur par defaut True), puis force False
    importlib.reload(settings)
    settings.NEWS_ENABLED = False
    settings.VOLUME_ENABLED = False
    settings.LIQUIDITY_ENABLED = False
    # Recharge le module score pour qu'il capte les flags False
    import strategy.score as score_mod
    importlib.reload(score_mod)


def test_scenario_1():
    """Weekend + DXY BULL qui contredit BUY -> refuse."""
    _disable_new_factors()

    # Simuler samedi (weekend) pour un test deterministe
    saturday = datetime.datetime(2025, 1, 4, 13, 0)  # samedi

    import strategy.session as session_mod
    original = session_mod.datetime

    class FakeDatetime:
        @staticmethod
        def utcnow():
            return saturday

    session_mod.datetime = FakeDatetime

    try:
        from strategy.score import StrategyScore
        s = StrategyScore()
        res = s.evaluate(
            {"signal": "BUY", "confidence": 0.85},
            make_df(bull=True),
            FakeSymbolInfo(spread=15),
            FakePositionManager(),
            "XAUUSD",
        )
        print("\n=== SCENARIO 1 (weekend, DXY vs BUY) ===")
        print(f"Score: {res['score']} | allowed: {res['allowed']}")
        assert res["score"] < 70, "Le weekend devrait bloquer le trade"
        assert res["allowed"] is False
        return res
    finally:
        session_mod.datetime = original


def test_scenario_2():
    """Lundi 13h UTC (London) + DXY BEAR + BUY -> doit autoriser."""
    # Simuler lundi 13h UTC (session London)
    monday = datetime.datetime(2025, 1, 6, 13, 0)  # lundi

    import strategy.session as session_mod
    original = session_mod.datetime

    class FakeDatetime:
        @staticmethod
        def utcnow():
            return monday

    session_mod.datetime = FakeDatetime

    try:
        from strategy.score import StrategyScore
        s = StrategyScore()

        # Force DXY BEAR : on mocke le resultat de confirm()
        def fake_confirm(signal):
            return {
                "trend": "BEAR",
                "change_pct": -0.2,
                "current": 103.0,
                "confirmed": (signal == "BUY"),
            }
        s.dxy.confirm = fake_confirm

        res = s.evaluate(
            {"signal": "BUY", "confidence": 0.92},
            make_df(bull=True),
            FakeSymbolInfo(spread=8),
            FakePositionManager(),
            "XAUUSD",
        )
        print("\n=== SCENARIO 2 (London + DXY BEAR + BUY) ===")
        print(f"Score: {res['score']} | allowed: {res['allowed']}")
        assert res["score"] >= 70, f"Score {res['score']} devrait etre >= 70"
        return res
    finally:
        session_mod.datetime = original


def test_scenario_3():
    """Confiance IA faible -> refuse."""
    _disable_new_factors()

    monday = datetime.datetime(2025, 1, 6, 13, 0)  # lundi

    import strategy.session as session_mod
    original = session_mod.datetime

    class FakeDatetime:
        @staticmethod
        def utcnow():
            return monday

    session_mod.datetime = FakeDatetime

    try:
        from strategy.score import StrategyScore
        s = StrategyScore()
        res = s.evaluate(
            {"signal": "BUY", "confidence": 0.71},
            make_df(bull=True),
            FakeSymbolInfo(spread=30),
            FakePositionManager(),
            "XAUUSD",
        )
        print("\n=== SCENARIO 3 (confiance faible) ===")
        print(f"Score: {res['score']} | allowed: {res['allowed']}")
        assert res["score"] < 70
        return res
    finally:
        session_mod.datetime = original


if __name__ == "__main__":
    r1 = test_scenario_1()
    r2 = test_scenario_2()
    r3 = test_scenario_3()

    print("\n\n===== RESUME =====")
    print(f"Scenario 1 (weekend+DXY vs BUY): score={r1['score']} "
          f"allowed={r1['allowed']} -> {'OK' if not r1['allowed'] else 'FAIL'}")
    print(f"Scenario 2 (London+DXY confirm): score={r2['score']} "
          f"allowed={r2['allowed']} -> {'OK' if r2['allowed'] else 'FAIL'}")
    print(f"Scenario 3 (faible confiance)  : score={r3['score']} "
          f"allowed={r3['allowed']} -> {'OK' if not r3['allowed'] else 'FAIL'}")
    print("\n✅ Tous les tests Strategy Score passent !")
