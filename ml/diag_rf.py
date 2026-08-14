"""Diagnostic: entraîner Random Forest rapidement.
- n_jobs=-1 dans RandomForestClassifier utilise des THREADS (sans MemoryError)
- Pas de RandomizedSearchCV(n_jobs=-1) qui spawn des processus gourmands en mémoire
"""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from ml.dataset import TradingDataset
from config.settings import DATASET_PATH


def main():
    print("=== CHARGEMENT DATASET ===", flush=True)
    dataset = TradingDataset(DATASET_PATH)
    X_train, X_test, y_train, y_test = dataset.prepare()
    print(f"Train: {X_train.shape}", flush=True)
    print(f"Test: {X_test.shape}", flush=True)

    print("=== RANDOM FOREST TRAINING (threads) ===", flush=True)
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=18,
        min_samples_split=5,
        min_samples_leaf=2,
        max_features="sqrt",
        random_state=42,
        n_jobs=-1  # threads via OpenMP, pas de processus
    )
    model.fit(X_train, y_train)
    print("RF FIT OK", flush=True)

    pred = model.predict(X_test)
    acc = accuracy_score(y_test, pred)
    print(f"Test Accuracy: {acc:.4f}", flush=True)

    import joblib
    joblib.dump(model, "models/rf_gold.pkl")
    print("RANDOM FOREST SAVED OK", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)

