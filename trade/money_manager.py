"""
Professional Money Manager
"""


class MoneyManager:

    def __init__(self):

        pass

    def compute_lot(
        self,
        capital,
        risk_percent,
        entry,
        stop,
        contract_size=100,
    ):

        risk_money = capital * risk_percent

        stop_distance = abs(
            entry - stop
        )

        if stop_distance <= 0:
            return 0

        lot = (
            risk_money /
            (
                stop_distance *
                contract_size
            )
        )

        # Arrodir a 4 decimales pour conserver les micro-lots
        # sur petit capital (ex: 160$ -> lot ~0.0024)
        # et ne jamais descendre sous le lot minimum 0.01.
        lot = round(lot, 4)

        return max(lot, 0.01)
