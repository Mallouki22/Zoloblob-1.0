"""
Trade Filter

Décide si un trade peut être exécuté.
Integre la confirmation DXY comme filtre macro pour l'or.

Correlation DXY / XAUUSD :
    BUY  XAUUSD + DXY BULL -> refuse (dollar fort = or baisse)
    BUY  XAUUSD + DXY BEAR -> OK     (dollar faible = or monte)
    SELL XAUUSD + DXY BULL -> OK     (dollar fort = or baisse)
    SELL XAUUSD + DXY BEAR -> refuse (dollar faible = or monte)
    DXY NEUTRAL            -> pas d'avis, on laisse passer
"""

from datetime import datetime

from config.settings import DXY_REQUIRE_CONFIRMATION
from strategy.dxy_confirmation import DXYConfirmation


class TradeFilter:

    def __init__(
        self,
        min_confidence=0.70,
        max_spread=40
    ):

        self.min_confidence = min_confidence
        self.max_spread = max_spread
        self.dxy = DXYConfirmation()

    def check(
        self,
        prediction,
        symbol_info,
        position_manager,
        symbol
    ):

        # --- Signal WAIT ---
        if prediction["signal"] == "WAIT":
            return False, "Signal WAIT"

        # --- Confiance ---
        if prediction["confidence"] < self.min_confidence:
            return False, "Confiance insuffisante"

        # --- Spread ---
        if symbol_info.spread > self.max_spread:
            return False, "Spread trop élevé"

        # --- Position déjà ouverte ---
        if position_manager.has_position(symbol):
            return False, "Position déjà ouverte"

        # --- Confirmation DXY (filtre macro) ---
        if DXY_REQUIRE_CONFIRMATION:
            dxy_info = self.dxy.confirm(
                prediction["signal"]
            )
            confirmed = dxy_info["confirmed"]
            trend = dxy_info["trend"]
            change = dxy_info["change_pct"]

            # Afficher le contexte macro
            print("\n===== DXY CONTEXTE =====")
            print(f"Symbole  : {dxy_info['symbol']}")
            print(f"Tendance : {trend}")
            print(f"Variation: {change}%")
            print(f"Prix     : {dxy_info['current']}")

            if confirmed is False:
                return False, (
                    f"DXY {trend} contredit le signal "
                    f"{prediction['signal']}"
                )

            if confirmed is True:
                print(
                    f"DXY {trend} confirme le signal "
                    f"{prediction['signal']} ✅"
                )
            else:
                print(
                    "DXY NEUTRAL : pas d'avis macro, "
                    "on laisse passer"
                )

        return True, "OK"

