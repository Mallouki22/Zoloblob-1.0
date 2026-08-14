"""Diagnostic: entraîner uniquement LightGBM pour isoler l'erreur."""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scipy.stats import randint, uniform
from sklearn.model_selection import RandomizedSearchCV
from lightgbm import LGBMClassifier
from sklearn.metrics import accuracy_score
from ml.dataset import TradingDataset
from config.settings import DATASET_PATH


def main():
    print("=== CHARGEMENT DATASET ===", flush=True)
    dataset = TradingDataset(DATASET_PATH)
    X_train, X_test, y_train, y_test = dataset.prepare()
    print(f"Train: {X_train.shape}", flush=True)
    print(f"Test: {X_test.shape}", flush=True)

    print("=== LIGHTGBM TRAINING ===", flush=True)
    base_model = LGBMClassifier(
        objective="multiclass",
        num_class=3,
        metric="multi_logloss",
        random_state=42,
        n_jobs=1,
        verbose=-1
    )
    param_grid = {
        "n_estimators": randint(100, 300),
        "max_depth": randint(3, 10),
        "learning_rate": uniform(0.01, 0.15),
        "subsample": uniform(0.6, 0.4),
        "colsample_bytree": uniform(0.6, 0.4),
        "min_child_weight": randint(1, 8),
        "reg_alpha": uniform(0, 1),
        "reg_lambda": uniform(0.5, 2),
        "num_leaves": randint(15, 50)
    }
    search = RandomizedSearchCV(
        estimator=base_model,
        param_distributions=param_grid,
        n_iter=10,
        scoring="accuracy",
        cv=3,
        verbose=1,
        random_state=42,
        n_jobs=1
    )
    search.fit(X_train, y_train)
    model = search.best_estimator_
    print(f"Best CV Score: {search.best_score_:.4f}", flush=True)
    pred = model.predict(X_test)
    print(f"Test Accuracy: {accuracy_score(y_test, pred):.4f}", flush=True)
    import joblib
    joblib.dump(model, "models/lightgbm_gold.pkl")
    print("LIGHTGBM SAVED OK", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
