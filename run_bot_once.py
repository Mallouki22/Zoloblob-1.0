"""
Run Bot: une seule iteration de decision (comme run_bot.py)
Reproduit la boucle de decision du TradingEngine sans attendre
la fermeture de la bougie M15.
"""

import traceback

from execution.orders import OrderManager
from strategy.risk import RiskManager
from ml.predictor import Predictor
from data.market_data import MarketDataManager
from execution.trade_executor import TradeExecutor
from execution.position_manager import PositionManager
from config.settings import RISK_PERCENT, DEFAULT_SYMBOL


def main():

    print("=" * 50)
    print("  AI TRADING BOT - XAUUSD M15 (1 iteration)")
    print("=" * 50)

    # 1. Connexion
    order_manager = OrderManager()
    account = order_manager.client.account_info()
    print(f"Compte: {account.login}")
    print(f"Solde: {account.balance:.2f}")
    print(f"Risque: {RISK_PERCENT*100}% par trade")

    # 2. Predictor (ML ensemble)
    predictor = Predictor()

    # 3. Risk manager
    risk_manager = RiskManager(
        capital=account.balance,
        risk=RISK_PERCENT
    )

    # 4. Position manager
    position_manager = PositionManager()
    print(f"Positions ouvertes: {len(position_manager.get_positions())}")

    # 5. Market data (mise a jour)
    print("\n=== CHARGEMENT DES DONNEES ===")
    market = MarketDataManager()
    market.initialize()
    df = market.update()

    # 6. Prediction ML
    print("\n=== PREDICTION ML (ensemble vote pondere) ===")
    prediction = predictor.predict(df)
    print("Signal      :", prediction["signal"])
    print("Confidence  :", round(prediction["confidence"], 3))
    print("ATR         :", prediction["atr"])
    print("Close       :", prediction["price"])
    print("Time        :", prediction["time"])

    # 7. Trade Executor (score + filtre + lot + SL/TP + ordre)
    print("\n=== DECISION DU BOT ===")
    symbol = order_manager.client.find_symbol(DEFAULT_SYMBOL)
    executor = TradeExecutor(
        order_manager=order_manager,
        position_manager=position_manager,
        risk_manager=risk_manager
    )
    opened = executor.execute(
        prediction,
        symbol,
        df=df
    )

    if opened:
        print("\n✅ LE BOT A OUVERT UNE POSITION")
    else:
        print("\nℹ️ Le bot n'a pas trade (signal WAIT, refus ou seuil non atteint)")

    # 8. Positions apres
    print("\n=== POSITIONS APRES DECISION ===")
    for p in position_manager.get_positions():
        print(f"  Ticket={p.ticket} {p.symbol} type={p.type} "
              f"vol={p.volume} entry={p.price_open} sl={p.sl} tp={p.tp} "
              f"profit={p.profit:.2f}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("\n❌ ERREUR:", e)
        traceback.print_exc()
