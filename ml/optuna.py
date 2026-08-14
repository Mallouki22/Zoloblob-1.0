import joblib
import numpy as np
import optuna

from ml.dataset import TradingDataset
from backtest.engine import BacktestEngine


dataset = TradingDataset(
    "datasets/XAUUSD_ML_100k.parquet"
)

X_train, X_test, y_train, y_test = dataset.prepare()

model = joblib.load(
    "models/xgboost_gold.pkl"
)

predictions = model.predict(X_test)

probabilities = model.predict_proba(X_test)

confidence = np.max(
    probabilities,
    axis=1
)


def objective(trial):

    confidence_threshold = trial.suggest_float(
        "confidence_threshold",
        0.45,
        0.80
    )

    atr_multiplier = trial.suggest_float(
        "atr_multiplier",
        1.0,
        3.0
    )

    reward_ratio = trial.suggest_float(
        "reward_ratio",
        1.0,
        4.0
    )

    lookahead = trial.suggest_int(
        "lookahead",
        10,
        40
    )

    max_buy = trial.suggest_int(
        "max_buy_positions",
        1,
        5
    )

    max_sell = trial.suggest_int(
        "max_sell_positions",
        1,
        5
    )

    engine = BacktestEngine(
        df=X_test,
        predictions=predictions,
        confidence=confidence,
        capital=160,
        atr_multiplier=atr_multiplier,
        reward_ratio=reward_ratio,
        lookahead=lookahead,
        confidence_threshold=confidence_threshold,
        max_buy_positions=max_buy,
        max_sell_positions=max_sell
    )

    engine.run()

    return engine.capital


study = optuna.create_study(
    direction="maximize"
)

study.optimize(
    objective,
    n_trials=100
)

print("\n===== BEST PARAMETERS =====")

print(study.best_value)

for k, v in study.best_params.items():

    print(
        f"{k} : {v}"
    )