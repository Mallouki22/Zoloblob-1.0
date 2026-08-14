"""
Test de la rotation automatique des APIs News.

Valide :
    1. La rotation Finnhub -> FMP -> Marketaux quand la premiere echoue
    2. Le cooldown d'une API en erreur (ne re-essaie pas trop vite)
    3. Le basculement automatique quand toutes les APIs sont en erreur

Ne fait PAS de vrais appels reseau : on mocke les methodes _fetch_*.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from strategy.news_manager import NewsManager


def make_events(source, impact="low"):
    """Fabrique un evenement factice."""
    from datetime import datetime, timezone
    return [{
        "time": datetime.now(timezone.utc),
        "name": f"Event {source}",
        "country": "US",
        "impact": impact,
        "source": source,
    }]


def test_rotation_on_failure():
    """Quand Finnhub echoue, on doit basculer sur FMP."""
    nm = NewsManager()
    nm.api_order = ["finnhub", "fmp", "marketaux"]
    nm.cache = None
    nm.cache_time = 0.0
    nm.api_fail_time = {}
    nm.current_api_index = 0

    calls = []

    def fake_fetch_finnhub(key):
        calls.append("finnhub")
        raise Exception("rate limit")

    def fake_fetch_fmp(key):
        calls.append("fmp")
        return make_events("fmp")

    nm._fetch_finnhub = fake_fetch_finnhub
    nm._fetch_fmp = fake_fetch_fmp
    nm._fetch_marketaux = lambda key: calls.append("marketaux") or []

    events = nm._fetch_events()

    print(f"\nRotation: appels = {calls}")
    print(f"Evenements recus: {len(events)} (source={events[0]['source'] if events else None})")

    assert "finnhub" in calls, "Finnhub aurait du etre essaye"
    assert "fmp" in calls, "FMP aurait du etre essaye apres l'echec"
    assert "marketaux" not in calls, "Marketaux ne devrait pas etre appele"
    assert len(events) == 1 and events[0]["source"] == "fmp"
    # Finnhub doit etre en cooldown
    assert not nm._api_available("finnhub"), "Finnhub devrait etre en cooldown"

    return True


def test_rotation_all_fail():
    """Quand toutes les APIs echouent, retour liste vide."""
    nm = NewsManager()
    nm.api_order = ["finnhub", "fmp", "marketaux"]
    nm.cache = None
    nm.cache_time = 0.0
    nm.api_fail_time = {}
    nm.current_api_index = 0

    nm._fetch_finnhub = lambda key: (_ for _ in ()).throw(Exception("fail"))
    nm._fetch_fmp = lambda key: (_ for _ in ()).throw(Exception("fail"))
    nm._fetch_marketaux = lambda key: (_ for _ in ()).throw(Exception("fail"))

    events = nm._fetch_events()
    print(f"\nToutes les APIs en erreur -> events={len(events)}")
    assert events == [], "Devrait retourner une liste vide"

    # Les 3 doivent etre en cooldown
    for api in nm.api_order:
        assert not nm._api_available(api), f"{api} devrait etre en cooldown"

    return True


def test_cooldown_expiry():
    """Apres le timeout, une API en erreur redevient disponible."""
    nm = NewsManager()
    nm.rotation_timeout = 1000

    nm.api_fail_time = {"finnhub": time.time() - 2000}  # expire depuis longtemps
    nm.api_fail_time = {"fmp": time.time()}             # vient de tomber

    assert nm._api_available("finnhub"), "Finnhub devrait etre dispo (timeout expire)"
    assert not nm._api_available("fmp"), "FMP devrait etre en cooldown"

    print("\nCooldown: finnhub dispo, fmp en cooldown -> OK")
    return True


def test_cache_prevents_spam():
    """Le cache evite de rappeler les APIs trop souvent."""
    nm = NewsManager()
    nm.cache_seconds = 300
    nm.cache = make_events("fmp", impact="medium")
    nm.cache_time = time.time()

    nm._fetch_events = lambda: (_ for _ in ()).throw(AssertionError("API appelee!"))

    events = nm.get_events()
    print(f"\nCache: get_events retourne {len(events)} events sans appel API")

    assert len(events) == 1, "Le cache devrait etre utilise"
    return True


if __name__ == "__main__":
    test_rotation_on_failure()
    test_rotation_all_fail()
    test_cooldown_expiry()
    test_cache_prevents_spam()

    print("\n\nâœ… Tous les tests de rotation News passent !")


