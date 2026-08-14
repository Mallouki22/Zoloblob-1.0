"""
XGBoost Training - Version rapide (sans RandomizedSearchCV)

Entraine un XGBClassifier avec des hyperparametres raisonnables
sur les 30 meilleures features (sans setup_score).
"""

import os
import joblib
import time
from xgboost import XGBClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score
)

from ml.dataset import TradingDataset


MODEL_PATH = "models/xgboost_gold.pkl"
DATASET_PATH = "datasets/XAUUSD_ML_100k.parquet"


def train():

    t0 = time.time()

    # ==========================
    # Chargement du dataset
    # ==========================

    dataset = TradingDataset(DATASET_PATH)

    X_train, X_test, y_train, y_test = dataset.prepare()

    print("\n===== DATASET =====")
    print(f"Train : {X_train.shape}")
    print(f"Test  : {X_test.shape}")

    # ==========================
    # Feature selection : top 30
    # ==========================

    print("\nProbe XGBoost pour feature selection...")

    probe = XGBClassifier(
        n_estimators=100,
        max_depth=6,
        random_state=42,
        n_jobs=-1,
        eval_metric="mlogloss"
    )
    probe.fit(X_train, y_train)

    importance = sorted(
        zip(
            X_train.columns,
            probe.feature_importances_
        ),
        key=lambda x: x[1],
        reverse=True
    )

    top_features = [
        feature
        for feature, _ in importance[:30]
    ]

    print("\n===== TOP 30 FEATURES =====")
    for feature, score in importance[:30]:
        print(f"{feature:<24} {score:.4f}")

    X_train = X_train[top_features]
    X_test = X_test[top_features]

    # ==========================
    # Modèle
    # ==========================

    # Gestion du desequilibre
    count_wait = (y_train == 1).sum()
    count_signal = (y_train != 1).sum()

    print(f"\n===== CLASS WEIGHTS =====")
    print(f"WAIT      : {count_wait}")
    print(f"BUY/SELL  : {count_signal}")

    class_weights = {0: 1.0, 1: 1.0, 2: 1.0}
    if count_signal > 0:
        class_weights[1] = count_signal / max(count_wait, 1)
        class_weights[0] = 1.0
        class_weights[2] = 1.0

    sample_weight = y_train.map(class_weights).values

    model = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=3,
        gamma=0.1,
        reg_alpha=0.1,
        reg_lambda=1.0,
    )

    print("\nEntrainement XGBoost (300 arbres)...")

    model.fit(
        X_train,
        y_train,
        sample_weight=sample_weight
    )

    # ==========================
    # Sauvegarde
    # ==========================

    os.makedirs("models", exist_ok=True)

    joblib.dump(
        model,
        MODEL_PATH
    )

    print(f"\nModele sauvegarde : {MODEL_PATH}")

    # ==========================
    # Évaluation
    # ==========================

    predictions = model.predict(X_test)

    print("\n===== ACCURACY =====")
    print(f"{accuracy_score(y_test, predictions):.4f}")

    print("\n===== CLASSIFICATION REPORT =====")
    print(
        classification_report(
            y_test,
            predictions
        )
    )

    print("\n===== CONFUSION MATRIX =====")
    print(
        confusion_matrix(
            y_test,
            predictions
        )
    )

    # ==========================
    # Importance des variables
    # ==========================

    print("\n===== FEATURE IMPORTANCE =====")

    importance = sorted(
        zip(
            X_train.columns,
            model.feature_importances_
        ),
        key=lambda x: x[1],
        reverse=True
    )

    for feature, score in importance:
        print(f"{feature:<20} {score:.4f}")

    print(f"\nTemps total : {time.time() - t0:.1f}s")

    return model


if __name__ == "__main__":
    train()

