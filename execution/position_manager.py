"""
Position Manager

Gestion des positions ouvertes.
"""

import MetaTrader5 as mt5

from mt5.client import MT5Client


class PositionManager:

    def __init__(self):

        self.client = MT5Client()

        self.client.initialize()

    def get_positions(self, symbol=None):

        if symbol is None:
            positions = mt5.positions_get()

        else:
            positions = mt5.positions_get(
                symbol=symbol
            )

        if positions is None:
            return []

        return list(positions)

    def has_position(self, symbol=None):

        return len(
            self.get_positions(symbol)
        ) > 0

    def count(self, symbol=None):

        return len(
            self.get_positions(symbol)
        )

    def total_profit(self):

        positions = self.get_positions()

        return sum(
            position.profit
            for position in positions
        )
    def update_stop_loss(
        self,
        ticket,
        new_sl,
        tp
    ):

        request = {

            "action": mt5.TRADE_ACTION_SLTP,

            "position": ticket,

            "sl": new_sl,

            "tp": tp

        }

        return mt5.order_send(request)
    def get_position_by_ticket(
        self,
        ticket
    ):

        positions = self.get_positions()

        for position in positions:

            if position.ticket == ticket:

                return position

        return None

    def close_position(
        self,
        ticket
    ):

        print(
            f"Fermeture position {ticket}"
        )

        # à implémenter plus tard