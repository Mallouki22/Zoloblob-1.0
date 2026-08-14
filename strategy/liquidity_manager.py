"""
Liquidity Manager

Analyse la profondeur de marche (Market Depth) pour mesurer la liquidite
disponible sur le symbole. Une liquidite elevee reduit le glissement (slippage)
et rend l'execution plus fiable.

Utilise le Market Book de MT5 :
    - market_book_add   : s'abonner au flux de profondeur
    - market_book_get   : recuperer les niveaux (prix + volume)
    - market_book_release : se desabonner

Si le broker ne fournit pas le Market Book pour le symbole (frequent pour
les CFD sur l'or), le gestionnaire bascule automatiquement sur un fallback
base sur le spread et la taille minimale des lots.
"""

import time

import MetaTrader5 as mt5

from config.settings import (
    LIQUIDITY_ENABLED,
    LIQUIDITY_DEPTH_LEVELS,
    MAX_SPREAD,
)


class LiquidityManager:

    def __init__(self):
        self.enabled = LIQUIDITY_ENABLED
        self.depth_levels = LIQUIDITY_DEPTH_LEVELS
        self.max_spread = MAX_SPREAD
        self.book_supported = None      # None = inconnu, True/False apres test
        self.book_checked_at = 0.0
        self._book_cache = None         # dernier book recu
        self._cache_time = 0.0

    # ------------------------------------------------------------------
    # Market Book (MT5)
    # ------------------------------------------------------------------

    def _is_book_supported(self, symbol):
        """Verifie une fois si le market book est disponible pour le symbole."""
        # Re-test toutes les 10 minutes (le broker peut changer d'etat)
        if self.book_supported is not None and time.time() - self.book_checked_at < 600:
            return self.book_supported

        supported = False
        try:
            result = mt5.market_book_add(symbol)
            if result is True:
                # Laisser un instant au flux pour se mettre a jour
                time.sleep(0.2)
                book = mt5.market_book_get(symbol)
                supported = book is not None and len(book) > 0
            mt5.market_book_release(symbol)
        except Exception:
            supported = False

        self.book_supported = supported
        self.book_checked_at = time.time()
        return supported

    def _get_market_book(self, symbol):
        """Recupere les niveaux du market book pour le symbole."""
        try:
            mt5.market_book_add(symbol)
            time.sleep(0.1)
            book = mt5.market_book_get(symbol)
            mt5.market_book_release(symbol)
            return book
        except Exception:
            return None

    def _compute_depth(self, symbol):
        """
        Calcule la liquidite de profondeur.

        Retourne:
            dict {
                "total_volume": float,  # volume cumule aux niveaux demontres
                "bid_depth": float,
                "ask_depth": float,
                "bid_volume": float,
                "ask_volume": float,
                "levels": int,
            }
        """
        book = self._get_market_book(symbol)
        if book is None:
            return None

        bid_volume = 0.0
        ask_volume = 0.0
        bid_depth = 0.0
        ask_depth = 0.0
        levels = 0

        for level in book[: self.depth_levels * 2]:
            try:
                price = level.price
                volume = level.volume
            except Exception:
                continue

            if volume <= 0:
                continue

            levels += 1

            # Le type du niveau (bid/ask) depend de la position dans le book
            if level.type in (mt5.BOOK_TYPE_SELL, mt5.BOOK_TYPE_BUY_MARKET):
                bid_volume += volume
                bid_depth += price * volume
            elif level.type in (mt5.BOOK_TYPE_BUY, mt5.BOOK_TYPE_SELL_MARKET):
                ask_volume += volume
                ask_depth += price * volume

        return {
            "total_volume": bid_volume + ask_volume,
            "bid_depth": round(bid_depth, 2),
            "ask_depth": round(ask_depth, 2),
            "bid_volume": round(bid_volume, 2),
            "ask_volume": round(ask_volume, 2),
            "levels": levels,
        }

    # ------------------------------------------------------------------
    # Fallback (spread + tick volume)
    # ------------------------------------------------------------------

    def _fallback_liquidity(self, symbol, symbol_info=None):
        """
        Approximation de la liquidite via le spread et le tick volume.
        S'execute quand le market book n'est pas disponible.
        """
        if symbol_info is None:
            try:
                symbol_info = mt5.symbol_info(symbol)
            except Exception:
                symbol_info = None

        spread = getattr(symbol_info, "spread", None) if symbol_info else None
        tick_volume = getattr(symbol_info, "volume", None) if symbol_info else None

        return {
            "spread": spread,
            "tick_volume": tick_volume,
            "book": None,
            "fallback": True,
        }

    # ------------------------------------------------------------------
    # Score
    # ------------------------------------------------------------------

    def score(self, symbol, symbol_info=None):
        """
        Score de liquidite entre 0.0 et 1.0.

        - Market book disponible : score base sur le volume de profondeur
        - Fallback spreads        : plus le spread est faible, plus le score est haut
        - Donnees indisponibles   : 0.5 (neutre)

        Retourne: (score, infos_dict)
        """
        if not self.enabled:
            return 1.0, {"enabled": False}

        # 1. Essai Market Book si supporte
        try:
            if self._is_book_supported(symbol):
                depth = self._compute_depth(symbol)
                if depth and depth["total_volume"] > 0:
                    # Normaliser le volume par rapport a un seuil arbitraire
                    volume = depth["total_volume"]
                    # Ex: 100 lots de profondeur = liquidite ideale
                    score = min(1.0, volume / 100.0)
                    if depth["levels"] < 2:
                        score *= 0.8  # peu de niveaux -> penalite legere
                    return score, {**depth, "fallback": False}
        except Exception as e:
            print(f"Liquidity: market book erreur -> {e}")

        # 2. Fallback spread
        try:
            info = self._fallback_liquidity(symbol, symbol_info)
            spread = info.get("spread")
            if spread is not None and spread > 0:
                # Spread <= 10 -> quasi parfait ; >= MAX_SPREAD -> 0
                score = max(0.0, 1.0 - (spread / self.max_spread))
                info["score"] = round(score, 3)
                return score, info
        except Exception as e:
            print(f"Liquidity: fallback erreur -> {e}")

        # 3. Neutre
        return 0.5, {"fallback": True, "available": False}

