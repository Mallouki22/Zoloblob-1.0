"""
Test : Vérifier l'état du marché (ouvert/fermé) pour XAUUSD.
"""
from datetime import datetime

from mt5.client import MT5Client


def main():

    client = MT5Client()
    client.initialize()

    symbol = client.find_symbol("XAUUSD")
    tick = client.symbol_tick(symbol)

    if tick is None:
        print("❌ Aucun tick disponible - marche probablement FERME")
        return

    print("Symbole :", symbol)
    print("Bid :", tick.bid)
    print("Ask :", tick.ask)
    print("Spread :", round(tick.ask - tick.bid, 2))

    tick_time = datetime.fromtimestamp(tick.time)
    now = datetime.now()
    print("Heure du dernier tick :", tick_time.strftime("%Y-%m-%d %H:%M:%S"))
    print("Heure actuelle        :", now.strftime("%Y-%m-%d %H:%M:%S"))
    print("Age du tick           :", round((now - tick_time).total_seconds() / 60, 1), "minutes")

    if (now - tick_time).total_seconds() < 300:
        print("\n✅ Marche OUVERT - les ticks arrivent")
    else:
        print("\n⚠️ Marche probablement FERME (aucun tick recent)")


if __name__ == "__main__":
    main()

