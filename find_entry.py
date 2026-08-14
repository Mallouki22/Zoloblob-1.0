"""
Find Entry Point

Analyse les dernieres bougies M15 en continu (comme le bot en boucle)
jusqu'a trouver un signal d'entree valide (BUY ou SELL avec un score
suffisant), puis execute un VRAI trade via le TradeExecutor.

Le bot rejoue les N dernieres bougies; des qu'un point d'entree est
trouve, l'ordre est passe sur le marche reel.
"""

import traceback

from execution.orders import OrderManager
from strategy.risk import RiskManager
from ml.predictor import Predictor
from data.market_data import MarketDataManager
from execution.trade_executor import TradeExecutor
from execution.position_manager import PositionManager
from config.settings import RISK_PERCENT, DEFAULT_SYMBOL

# Nombre maximum de bougies a analyser avant d'abandonner
MAX_BARS_ANALYZED = 500
# Premiere bougie a partir de laquelle on analyse (laisse les indicateurs chauffer)
START_INDEX = 100
# Confiance IA minimale pre-filtre pour tenter un trade
MIN_IA = 0.50


def main():

    print("=" * 60)
    print("  FIND ENTRY - Analyse multi-bougies jusqu'a un point d'entree")
    print("=" * 60)

    # 1. Connexion
    order_manager = OrderManager()
    account = order_manager.client.account_info()
    print(f"Compte: {account.login}")
    print(f"Solde: {account.balance:.2f}")
    print(f"Risque: {RISK_PERCENT*100}% par trade")

    # 2. Predictor (ensemble ML)
    predictor = Predictor()

    # 3. Risk + position
    risk_manager = RiskManager(capital=account.balance, risk=RISK_PERCENT)
    position_manager = PositionManager()

    # Si deja en position, on ne cherche pas
    existing = position_manager.get_positions()
    print(f"Positions ouvertes: {len(existing)}")
    if existing:
        print("Deja en position -> pas de nouvelle entree.")
        return

    # 4. Charger plus de donnees pour analyser plus d'historique
    print("\n=== CHARGEMENT DES DONNEES ===")
    market = MarketDataManager()
    market.history_size = 1200  # garder 1200 bougies
    market.initialize()
    df = market.update()
    print(f"Dataframe: {len(df)} lignes, colonnes: {len(df.columns)}")

    # 5. Symbol reel
    symbol = order_manager.client.find_symbol(DEFAULT_SYMBOL)
    executor = TradeExecutor(
        order_manager=order_manager,
        position_manager=position_manager,
        risk_manager=risk_manager
    )

    # 6. Parcourir les bougies du passe vers le present
    total = len(df)
    start = min(START_INDEX, total - 10)
    analyzed = 0
    opened = False

    print("\n=== ANALYSE MULTI-BOUGIES ===")
    for i in range(start, total):

        if analyzed >= MAX_BARS_ANALYZED:
            print(f"\nℹ️ {MAX_BARS_ANALYZED} bougies analysees sans point d'entree valide.")
            break

        analyzed += 1

        # Fenetre cumulee jusqu'a la bougie i (comme le bot a l'instant i)
        window = df.iloc[: i + 1].reset_index(drop=True)

        try:
            prediction = predictor.predict(window)
        except Exception as e:
            print(f"[{i}] Erreur prediction: {e}")
            continue

        signal = prediction["signal"]
        confidence = prediction["confidence"]
        ts = prediction["time"]

        # Pre-filtre rapide: on ne tente que BUY/SELL avec confiance minimale
        if signal in ("BUY", "SELL") and confidence >= MIN_IA:
            print(f"\n[{i}] {ts} signal={signal} conf={confidence:.3f} "
                  f"-> tentative de trade...")

            try:
                opened = executor.execute(prediction, symbol, df=window)
            except Exception as e:
                print(f"[{i}] Erreur execution: {e}")
                traceback.print_exc()

            if opened:
                print("\n✅ POINT D'ENTREE TROUVE - TRADE OUVERT")
                break
            else:
                print(f"[{i}] Trade refuse par le bot (score/filtre). "
                      f"Analyse suivante...")
        else:
            print(f"[{i}] {ts} signal={signal} conf={confidence:.3f} "
                  f"(attente d'un signal plus fort...)")

    # 7. Resultat final
    print("\n=== RESULTAT ===")
    if not opened:
        print("Aucun point d'entree valide trouve sur la fenetre analysee.")
        print("Le bot reste patient et continue d'analyser les prochaines bougies.")

    for p in position_manager.get_positions():
        print(f"  POSITION OUVERTE: ticket={p.ticket} {p.symbol} "
              f"type={'BUY' if p.type == 0 else 'SELL'} vol={p.volume} "
              f"entry={p.price_open} sl={p.sl} tp={p.tp} profit={p.profit:.2f}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("\n❌ ERREUR:", e)
        traceback.print_exc()
