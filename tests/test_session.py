"""Test de la detection des sessions de trading."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import datetime

from strategy.session import SessionManager


def run():
    s = SessionManager()

    # Lundi (jour de semaine)
    cases = [
        (0, "tokyo"),            # 00h = Tokyo
        (4, "tokyo"),            # 04h = Tokyo (chevauché avec Sydney)
        (8, "london"),           # 08h = London + Tokyo
        (10, "london"),          # 10h = London
        (13, "london_newyork"),  # 13h = London + New York
        (15, "london_newyork"),  # 15h = London + New York
        (18, "newyork"),         # 18h = New York
        (22, "sydney"),          # 22h = Sydney
    ]

    print("\n=== SESSIONS (lundi) ===")
    all_ok = True
    for h, expected in cases:
        dt = datetime.datetime(2025, 1, 6, h, 0)
        info = s.get_session(dt)
        ok = info["name"] == expected
        all_ok = all_ok and ok
        print(f"  {h:>2}h UTC -> {info['name']:<15} "
              f"(attendu {expected}) {'OK' if ok else 'FAIL'}")

    # Weekend (samedi 4 janvier, dimanche 5 janvier 2025)
    for day, dayname in [(4, "Samedi"), (5, "Dimanche")]:
        dt = datetime.datetime(2025, 1, day, 13, 0)
        info = s.get_session(dt)
        ok = info["name"] == "weekend" and not info["open"]
        all_ok = all_ok and ok
        print(f"  {dayname} 13h -> {info['name']:<15} "
              f"open={info['open']} {'OK' if ok else 'FAIL'}")

    if all_ok:
        print("\n✅ Toutes les sessions sont correctement detectees !")
    else:
        print("\n❌ Certaines sessions sont incorrectes")


if __name__ == "__main__":
    run()

