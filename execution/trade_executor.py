"""
Trade Executor
"""

import MetaTrader5 as mt5

from strategy.position_size import PositionSizer
from strategy.stoploss import StopLossManager
from strategy.takeprofit import TakeProfitManager
from strategy.filter import TradeFilter
from strategy.score import StrategyScore
from utils.logger import TradingLogger
from strategy.breakeven import BreakEvenManager
from config.settings import HIGH_CONFIDENCE_OVERRIDE

class TradeExecutor:

    def __init__(
        self,
        order_manager,
        position_manager,
        risk_manager
    ):

        self.order_manager = order_manager
        self.position_manager = position_manager
        self.risk_manager = risk_manager

        self.sizer = PositionSizer()
        self.stoploss = StopLossManager()
        self.filter = TradeFilter()
        self.score = StrategyScore()
        self.takeprofit = TakeProfitManager()
        self.logger = TradingLogger()
        self.break_even = BreakEvenManager()

    def execute(
        self,
        prediction,
        symbol,
        df=None
    ):
        signal = prediction["signal"]
        confidence = prediction["confidence"]
        atr = prediction["atr"]
        symbol_info = self.order_manager.client.symbol_info(
            symbol
        )

        # --- Calcul du Strategy Score (multi-facteurs) ---
        score_result = self.score.evaluate(
            prediction,
            df,
            symbol_info,
            self.position_manager,
            symbol
        )
        self.score.show(score_result)

        if not score_result["allowed"]:

            # --- Derogation haute confiance ---
            # Si la confiance IA est tres elevee (> 0.9), on ne bloque pas
            # sur le score global : on laisse les protections de risque
            # dures (spread, position ouverte, DXY, news) decider.
            # NB: le filtre DXY macro ci-dessous reste actif.
            if confidence > HIGH_CONFIDENCE_OVERRIDE:
                print(
                    f"\n🔥 Haute confiance ({confidence:.3f} > "
                    f"{HIGH_CONFIDENCE_OVERRIDE}) : "
                    f"score global {score_result['score']} ignore, "
                    f"on passe aux protections de risque."
                )
            else:
                reason = (
                    f"Score {score_result['score']} "
                    f"< seuil {score_result['threshold']}"
                )

                print("\n🚫 Trade refusé (score) :", reason)

                self.logger.log(
                    symbol,
                    prediction,
                    None,
                    None,
                    None,
                    None,
                    reason
                )

                return False

        # --- Filtres complémentaires (spread max, position deja ouverte) ---
        allowed, reason = self.filter.check(
            prediction,
            symbol_info,
            self.position_manager,
            symbol
        )

        if not allowed:

            print("\n🚫 Trade refusé :", reason)

            self.logger.log(
                symbol,
                prediction,
                None,
                None,
                None,
                None,
                reason
            )

            return False

        tick = self.order_manager.client.symbol_tick(symbol)

        if tick is None:

            print("❌ Tick indisponible.")

            return

        if signal == "BUY":

            entry = tick.ask

        else:

            entry = tick.bid

        atr = prediction["atr"]

        sl, stop_distance = self.stoploss.calculate(
            signal,
            entry,
            atr
        )

        tp = self.takeprofit.calculate(
            signal,
            entry,
            stop_distance
        )

        balance = (
            self.order_manager
            .client
            .account_info()
            .balance
        )

        lot = self.sizer.calculate(
            symbol=symbol,
            balance=balance,
            risk_percent=self.risk_manager.risk,
            stop_loss_distance=stop_distance
        )

        print("\n===== TRADE =====")
        print("Signal :", signal)
        print("Entry  :", entry)
        print("Lot    :", lot)
        print("SL     :", sl)
        print("TP     :", tp)

        if signal == "BUY":

            result = self.order_manager.buy(
                symbol,
                lot,
                sl,
                tp
            )

        else:

            result = self.order_manager.sell(
                symbol,
                lot,
                sl,
                tp
            )
        status = "FAILED"

        if result is not None:

            if result.retcode == mt5.TRADE_RETCODE_DONE:

                status = "OPENED"

        self.logger.log(
            symbol,
            prediction,
            entry,
            sl,
            tp,
            lot,
            status
        )
        return status == "OPENED"
