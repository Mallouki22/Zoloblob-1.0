"""
Run Backtest
"""

import joblib
import numpy as np

from ml.dataset import TradingDataset
from backtest.engine import BacktestEngine
from config.settings import BACKTEST_CAPITAL


def main():


    # Charger dataset

    dataset = TradingDataset(
        "datasets/XAUUSD_ML_100k.parquet"
    )


    X_train, X_test, y_train, y_test = (
        dataset.prepare()
    )


    # Charger modèle

    model = joblib.load(
        "models/xgboost_gold.pkl"
    )

    # Utiliser uniquement les features du modele
    if hasattr(model, "feature_names_in_"):
        features = list(model.feature_names_in_)
        X_test = X_test[features]
        X_train = X_train[features]
        print(f"Features utilisees : {len(features)}")

    print("Generation des signaux...")




    proba = model.predict_proba(
        X_test
    )


    confidence = np.max(
        proba,
        axis=1
    )


    predictions = model.predict(
        X_test
    )
    print("\nConfidence moyenne :", confidence.mean())
    print("Confidence max :", confidence.max())
    print("Confidence min :", confidence.min())

    print("\n===== AVANT FILTRE =====")
    print("SELL :", np.sum(predictions == 0))
    print("WAIT :", np.sum(predictions == 1))
    print("BUY  :", np.sum(predictions == 2))

    # Filtre confiance 70%

    predictions[
        confidence < 0.40
    ] = 1
    print("\n===== APRÈS FILTRE =====")
    print("SELL :", np.sum(predictions == 0))
    print("WAIT :", np.sum(predictions == 1))
    print("BUY  :", np.sum(predictions == 2))

    # Préparer dataframe test

    df_test = X_test.copy()


    print(
        "Bougies test :",
        len(df_test)
    )


    engine = BacktestEngine(
        df_test,
        predictions,
        confidence,
        capital=BACKTEST_CAPITAL
    )


    results = engine.run()
    from ml.evaluator import ModelEvaluator

    evaluator = ModelEvaluator(results)

    print(evaluator.summary())

if __name__ == "__main__":

    main()