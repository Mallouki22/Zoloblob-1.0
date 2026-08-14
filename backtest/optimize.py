import joblib
import numpy as np

from ml.dataset import TradingDataset
from backtest.engine import BacktestEngine


def main():

    dataset = TradingDataset(
        "datasets/XAUUSD_ML_100k.parquet"
    )

    X_train, X_test, y_train, y_test = (
        dataset.prepare()
    )

    model = joblib.load(
        "models/xgboost_gold.pkl"
    )

    proba = model.predict_proba(
        X_test
    )

    predictions = model.predict(
        X_test
    )

    confidence = np.max(
        proba,
        axis=1
    )

    thresholds = [
        0.50,
        0.55,
        0.60,
        0.65,
        0.70
    ]

    print("\n===== OPTIMISATION =====")

    for threshold in thresholds:

        filtered = predictions.copy()

        filtered[
            confidence < threshold
        ] = 1

        engine = BacktestEngine(
            df=X_test,
            predictions=filtered,
            confidence=confidence,
            capital=160
        )

        results = engine.run()

        print("\n==============================")
        print(f"Seuil : {threshold}")
        print("==============================")
        print("Trades :", len(results))
        print("Capital :", round(engine.capital, 2))
        print("Wins :", engine.wins)
        print("Losses :", engine.losses)

        if len(results):

            print(
                "Win Rate :",
                round(
                    engine.wins / len(results) * 100,
                    2
                ),
                "%"
            )


if __name__ == "__main__":
    main()