"""
Bot Runner
Point d'entree pour le trading en direct.
"""

from bot.trading_engine import TradingEngine

from execution.orders import OrderManager
from strategy.risk import RiskManager
from ml.predictor import Predictor
from config.settings import RISK_PERCENT


def main():

    print("=" * 50)
    print("  AI TRADING BOT - XAUUSD M15")
    print("=" * 50)

    predictor = Predictor()

    order_manager = OrderManager()

    account = order_manager.client.account_info()
    print(f"Compte: {account.login}")
    print(f"Solde: {account.balance:.2f}")
    print(f"Risque: {RISK_PERCENT*100}% par trade")

    risk_manager = RiskManager(
        capital=account.balance,
        risk=RISK_PERCENT
    )

    engine = TradingEngine(
        predictor=predictor,
        order_manager=order_manager,
        risk_manager=risk_manager
    )

    try:
        engine.start()
    except KeyboardInterrupt:
        print("\nArret demande par l'utilisateur")
        engine.stop()
    except Exception as e:
        print(f"Erreur fatale: {e}")
        engine.stop()


if __name__ == "__main__":
    main()

