"""
Trading Engine

Cerveau du bot de trading.
Version amelioree avec monitoring des positions,
protection contre les pertes et statistiques avancees.
"""

import time
from bot.candle_watcher import CandleWatcher
from execution.position_manager import PositionManager
from execution.positions_monitor import PositionMonitor
from execution.trade_executor import TradeExecutor
from data.market_data import MarketDataManager
from data.downloader import DataDownloader
from config.settings import DEFAULT_SYMBOL
from config.settings import MAX_DAILY_LOSS, MAX_CONSECUTIVE_LOSSES
from utils.statistics import TradingStatistics


class TradingEngine:

    def __init__(
        self,
        predictor,
        order_manager,
        risk_manager
    ):

        self.predictor = predictor
        self.order_manager = order_manager
        self.risk_manager = risk_manager

        self.running = False
        self.watcher = CandleWatcher()

        self.position_manager = PositionManager()
        self.position_monitor = PositionMonitor(self.position_manager)
        self.executor = TradeExecutor(
            order_manager=self.order_manager,
            position_manager=self.position_manager,
            risk_manager=self.risk_manager
        )
        self.market = MarketDataManager()
        self.market.initialize()
        self.downloader = DataDownloader()
        self.symbol = self.order_manager.client.find_symbol(
            DEFAULT_SYMBOL
        )
        self.statistics = TradingStatistics()

        # Protection contre les pertes
        self.daily_initial_balance = None
        self.daily_loss = 0.0
        self.consecutive_losses = 0
        self.max_daily_loss = MAX_DAILY_LOSS
        self.max_consecutive_losses = MAX_CONSECUTIVE_LOSSES
        self.peak_balance = None

    def start(self):

        self.running = True

        print("Trading Engine demarre")
        print(f"Protections: Perte max journaliere {self.max_daily_loss*100}%, "
              f"Pertes consecutives max {self.max_consecutive_losses}")

        while self.running:

            try:

                self.watcher.wait_new_candle(
                    self.downloader
                )

                self.loop()

            except Exception as e:

                print(f"Erreur : {e}")

            time.sleep(5)

    def stop(self):

        self.running = False

        print("Trading Engine arrete")

    def show_prediction(
        self,
        prediction
    ):

        print("\n===== PREDICTION =====")

        print("Signal      :", prediction["signal"])

        print(
            "Confidence  :",
            round(prediction["confidence"], 3)
        )

        print("ATR         :", prediction["atr"])

        print("Close       :", prediction["price"])

        print("Time        :", prediction["time"])

    def _check_risk_limits(self):
        """Verifie les limites de risque avant de trader."""
        account = self.order_manager.client.account_info()
        balance = account.balance
        equity = account.equity

        # Initialiser le solde journalier
        if self.daily_initial_balance is None:
            self.daily_initial_balance = balance
            self.peak_balance = balance

        # Mettre a jour le pic de solde
        if balance > self.peak_balance:
            self.peak_balance = balance

        # 1. Perte journaliere
        daily_pnl = balance - self.daily_initial_balance
        daily_loss_pct = -daily_pnl / self.daily_initial_balance

        if daily_loss_pct >= self.max_daily_loss:
            print(f"Limite de perte journaliere atteinte: {daily_loss_pct*100:.2f}%")
            return False, "Max daily loss reached"

        # 2. Drawdown maximal
        if self.peak_balance > 0:
            drawdown = (self.peak_balance - balance) / self.peak_balance
            if drawdown >= 0.10:  # 10% max drawdown
                print(f"Drawdown maximum atteint: {drawdown*100:.2f}%")
                return False, "Max drawdown reached"

        # 3. Pertes consecutives
        if self.consecutive_losses >= self.max_consecutive_losses:
            print(f"Trop de pertes consecutives: {self.consecutive_losses}")
            return False, "Max consecutive losses reached"

        return True, "OK"

    def loop(self):

        # Verifier les limites de risque
        allowed, reason = self._check_risk_limits()
        if not allowed:
            print(f"Trading bloque: {reason}")
            self.statistics.add_refused()
            self.statistics.show()
            return

        df = self.market.update()

        prediction = self.predictor.predict(df)

        self.show_prediction(prediction)
        self.statistics.add_prediction(
            prediction["signal"]
        )

        # Gerer les positions existantes (Break Even, Trailing)
        self.position_monitor.update()

        opened = self.executor.execute(
            prediction,
            self.symbol,
            df=df
        )

        if opened:
            self.statistics.add_trade()
        else:
            self.statistics.add_refused()

        self.statistics.show()

