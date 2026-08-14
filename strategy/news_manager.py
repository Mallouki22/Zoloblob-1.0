"""
News Manager

Recupere les evenements economiques a fort impact (Fed, NFP, CPI, ...)
pour renforcer (ou bloquer) la decision du bot.

Utilise 3 sources en rotation automatique :
    1. Finnhub    (https://finnhub.io)   - Economic calendar
    2. FMP        (https://site.financialmodelingprep.com) - Economic calendar
    3. Marketaux  (https://www.marketaux.com) - News headlines

Si une API atteint sa limite de requetes (rate limit) ou tombe en erreur,
le gestionnaire bascule automatiquement sur la suivante apres un delai.

Le score renvoye est toujours entre 0.0 et 1.0 :
    1.0  -> aucun impact a venir, trading libre
    0.6  -> impact faible a venir
    0.2  -> impact moyen (CPI, PPI, ...) dans la fenetre
    0.0  -> impact haut (FOMC, NFP, ...) dans la fenetre => blocage
    0.5  -> donnees indisponibles => neutre (n'empeche pas le trade)
"""

import time
from datetime import datetime, timedelta, timezone

import requests

from config.settings import (
    NEWS_ENABLED,
    NEWS_API_KEYS,
    NEWS_API_ORDER,
    NEWS_ROTATION_TIMEOUT,
    NEWS_BLOCK_IMPACT,
    NEWS_PENALIZE_IMPACT,
    NEWS_LOOKAHEAD_HOURS,
    NEWS_CACHE_SECONDS,
)


# Mots-cles pour detecter les evenements lies a l'or / USD
GOLD_USD_KEYWORDS = [
    "fed", "fomc", "nonfarm", "nfp", "unemployment",
    "cpi", "inflation", "ppI", "gdp", "dollar", "usd",
    "gold", "xau", "interest rate", "powell", "treasury",
    "retail sales", "jobs", "payroll", "trade balance",
    "durable goods", "consumer confidence", "ism",
]


class NewsManager:

    def __init__(self):
        self.enabled = NEWS_ENABLED
        self.api_order = NEWS_API_ORDER
        self.api_keys = NEWS_API_KEYS
        self.rotation_timeout = NEWS_ROTATION_TIMEOUT
        self.block_impact = NEWS_BLOCK_IMPACT
        self.penalize_impact = NEWS_PENALIZE_IMPACT
        self.lookahead_hours = NEWS_LOOKAHEAD_HOURS
        self.cache_seconds = NEWS_CACHE_SECONDS

        # Etat de la rotation
        self.current_api_index = 0
        self.api_fail_time = {}       # {api_name: timestamp_epoch}

        # Cache pour eviter de spamer les APIs a chaque bougie
        self.cache = None             # liste d'evenements
        self.cache_time = 0.0

    # ------------------------------------------------------------------
    # Rotation des APIs
    # ------------------------------------------------------------------

    def _api_available(self, name):
        """Une API est-elle disponible (hors cooldown d'erreur) ?"""
        fail_time = self.api_fail_time.get(name, 0)
        return (time.time() - fail_time) > self.rotation_timeout

    def _mark_fail(self, name):
        """Marque une API en erreur pour la mettre en cooldown."""
        self.api_fail_time[name] = time.time()

    def _next_available_api(self):
        """Retourne le nom de la prochaine API disponible (rotation)."""
        for _ in range(len(self.api_order)):
            name = self.api_order[self.current_api_index]
            self.current_api_index = (self.current_api_index + 1) % len(self.api_order)
            if self._api_available(name):
                return name
        return None

    # ------------------------------------------------------------------
    # API - Fetch des evenements
    # ------------------------------------------------------------------

    def _fetch_finnhub(self, key):
        """Calendrier economique Finnhub."""
        url = "https://finnhub.io/api/v1/calendar/economic"
        today = datetime.now().date().isoformat()
        end = (datetime.now().date() + timedelta(days=3)).isoformat()
        params = {
            "token": key,
            "from": today,
            "to": end,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        events = []
        for item in data.get("economicCalendar", []):
            event_time = item.get("time", "")
            name = item.get("event", "")
            country = item.get("country", "")
            impact = item.get("impact")
            if not name or not event_time:
                continue

            # Impact Finnhub : "low" | "medium" | "high"
            impact = (impact or "medium").lower()
            if impact not in ("low", "medium", "high"):
                impact = "medium"

            try:
                # Finnhub renvoie "2025-01-06 13:30"
                dt = datetime.strptime(event_time, "%Y-%m-%d %H:%M")
                dt = dt.replace(tzinfo=timezone.utc)
            except Exception:
                continue

            events.append({
                "time": dt,
                "name": name,
                "country": country,
                "impact": impact,
                "source": "finnhub",
            })

        return events

    def _fetch_fmp(self, key):
        """Calendrier economique FMP."""
        url = "https://financialmodelingprep.com/stable/economic-calendar"
        params = {
            "apikey": key,
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        events = []
        if not isinstance(data, list):
            return events

        for item in data:
            name = item.get("event", "") or item.get("economicEvent", "")
            event_time = item.get("date", "") or item.get("time", "")
            impact = item.get("impact", "")
            country = item.get("country", "")
            if not name or not event_time:
                continue

            impact = str(impact).lower() if impact else "medium"
            # FMP peut renvoyer "High", "Medium", "Low" ou des entiers
            if impact in ("3", "high"):
                impact = "high"
            elif impact in ("2", "medium"):
                impact = "medium"
            elif impact in ("1", "low"):
                impact = "low"
            else:
                impact = "medium"

            try:
                dt = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
            except Exception:
                try:
                    dt = datetime.strptime(event_time, "%Y-%m-%d %H:%M:%S")
                    dt = dt.replace(tzinfo=timezone.utc)
                except Exception:
                    continue

            events.append({
                "time": dt,
                "name": name,
                "country": country,
                "impact": impact,
                "source": "fmp",
            })

        return events

    def _fetch_marketaux(self, key):
        """News financieres Marketaux (fallback tete de file)."""
        url = "https://api.marketaux.com/v1/news/all"
        params = {
            "api_token": key,
            "group": "business,finance",
            "limit": 50,
            "language": "en",
        }
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        events = []
        for item in data.get("data", []):
            title = item.get("title", "")
            published = item.get("published_at", "")
            if not title or not published:
                continue

            # On ne garde que les news en rapport avec or/USD/Fed
            low = title.lower()
            relevant = any(kw in low for kw in GOLD_USD_KEYWORDS)
            if not relevant:
                continue

            # Estimation de l'impact par mots-cles
            impact = "medium"
            if any(kw in low for kw in ["fed", "fomc", "nfp", "nonfarm", "cpi"]):
                impact = "high"
            elif any(kw in low for kw in ["gold", "xau", "dollar", "usd", "inflation"]):
                impact = "medium"
            else:
                impact = "low"

            try:
                dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
            except Exception:
                continue

            events.append({
                "time": dt,
                "name": title[:80],
                "country": "US",
                "impact": impact,
                "source": "marketaux",
            })

        return events

    def _fetch_events(self):
        """Tente les APIs en rotation jusqu'a obtenir des donnees."""
        api_name = self._next_available_api()
        if api_name is None:
            print("News: toutes les APIs sont en cooldown")
            return []

        fetch_map = {
            "finnhub": self._fetch_finnhub,
            "fmp": self._fetch_fmp,
            "marketaux": self._fetch_marketaux,
        }

        for i in range(len(self.api_order)):
            if api_name is None:
                api_name = self._next_available_api()
            if api_name is None:
                return []

            try:
                events = fetch_map[api_name](self.api_keys[api_name])
                if events:
                    return events
                self._mark_fail(api_name)
            except Exception as e:
                print(f"News: API {api_name} en erreur -> {e}")
                self._mark_fail(api_name)

            api_name = self._next_available_api()

        return []

    # ------------------------------------------------------------------
    # Interface publique
    # ------------------------------------------------------------------

    def get_events(self, force=False):
        """Retourne les evenements (avec cache)."""
        if not self.enabled:
            return []

        if (not force
                and self.cache is not None
                and time.time() - self.cache_time < self.cache_seconds):
            return self.cache

        events = self._fetch_events()
        self.cache = events
        self.cache_time = time.time()
        return events

    def upcoming_events(self, hours=None, force=False):
        """
        Evenements dans la fenetre [now, now + hours].
        """
        if hours is None:
            hours = self.lookahead_hours

        events = self.get_events(force=force)
        now = datetime.now(timezone.utc)
        horizon = now + timedelta(hours=hours)

        relevant = []
        for ev in events:
            # Fenetre un peu avant l'evenement pour couvrir la fuite d'info
            window_start = ev["time"] - timedelta(minutes=30)
            if window_start <= horizon and ev["time"] >= now - timedelta(minutes=30):
                relevant.append(ev)

        relevant.sort(key=lambda e: e["time"])
        return relevant

    def get_impact(self, force=False):
        """
        Determine l'impact news a venir.

        Retourne:
            dict {
                "level": "high" | "medium" | "low" | "none" | "unknown",
                "events": [ ... ],
                "source": str | None,
            }
        """
        if not self.enabled:
            return {"level": "none", "events": [], "source": None}

        try:
            events = self.upcoming_events(force=force)
        except Exception as e:
            print(f"News: erreur recuperation -> {e}")
            return {"level": "unknown", "events": [], "source": None}

        if not events:
            return {"level": "none", "events": [], "source": None}

        # L'impact le plus eleve parmi les evenements a venir
        levels = {"low": 1, "medium": 2, "high": 3}
        top = max(events, key=lambda e: levels.get(e["impact"], 2))

        return {
            "level": top["impact"],
            "events": events,
            "source": top["source"],
        }

    def score(self, force=False):
        """
        Score news entre 0.0 et 1.0.

        1.0 -> aucun impact, trading libre
        0.5 -> donnees indisponibles (neutre)
        0.2 -> impact moyen dans la fenetre
        0.0 -> impact haut dans la fenetre (blocage)
        """
        info = self.get_impact(force=force)
        level = info["level"]

        if level == "none":
            return 1.0, info
        if level == "low":
            return 0.6, info
        if level == "medium":
            return 0.2, info
        if level == "high":
            return 0.0, info
        # unknown -> neutre, n'empeche pas le trade
        return 0.5, info

    def blocks_trade(self, level):
        """Un niveau d'impact bloque-t-il completement le trade ?"""
        return level in self.block_impact

    def penalizes_trade(self, level):
        """Un niveau d'impact penalise-t-il le score ?"""
        return level in self.penalize_impact

