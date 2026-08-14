"""
Session Manager

Détecte la session de trading en cours (UTC) et leur qualité.
Sessions majeures pour l'or (XAUUSD):
    - Tokyo    : 00h - 09h UTC
    - Londres  : 07h - 16h UTC
    - New York : 12h - 21h UTC
    - Sydney   : 21h - 06h UTC
    - Overlap Londres/New York : 12h - 16h UTC (meilleure liquidite)
"""

from datetime import datetime, time as dtime, timedelta

from config.settings import (
    SESSION_TOKYO,
    SESSION_LONDON,
    SESSION_NEWYORK,
    SESSION_SYDNEY,
    SESSION_QUALITY,
    ALLOW_WEEKEND,
)


class SessionManager:

    def _in_interval(self, hour, start, end):
        """Vérifie si hour est dans [start, end), gère les intervalles de nuit."""
        if start <= end:
            return start <= hour < end
        # Intervalle qui passe minuit (ex: 21 -> 6)
        return hour >= start or hour < end

    def get_session(self, dt=None):
        """
        Retourne la session actuelle et sa qualité.

        Retourne:
            dict {
                "name": "london_newyork" | "london" | "newyork" | "tokyo" |
                        "sydney" | "off",
                "quality": float 0.0 - 1.0,
                "open": bool,
            }
        """
        if dt is None:
            dt = datetime.utcnow()

        # Weekend
        if dt.weekday() >= 5:
            return {
                "name": "weekend",
                "quality": SESSION_QUALITY["weekend"],
                "open": False,
            }

        hour = dt.hour

        in_tokyo = self._in_interval(hour, *SESSION_TOKYO)
        in_london = self._in_interval(hour, *SESSION_LONDON)
        in_newyork = self._in_interval(hour, *SESSION_NEWYORK)
        in_sydney = self._in_interval(hour, *SESSION_SYDNEY)

        # Overlap Londres + New York = meilleure liquidite
        if in_london and in_newyork:
            name = "london_newyork"
        elif in_london:
            name = "london"
        elif in_newyork:
            name = "newyork"
        elif in_tokyo:
            name = "tokyo"
        elif in_sydney:
            name = "sydney"
        else:
            name = "off"

        quality = SESSION_QUALITY[name]

        return {
            "name": name,
            "quality": quality,
            "open": quality > 0,
        }

