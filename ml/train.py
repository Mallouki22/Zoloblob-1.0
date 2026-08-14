"""
XGBoost Training
"""

import os
import joblib
from scipy.stats import randint
from scipy.stats import uniform

from sklearn.model_selection import RandomizedSearchCV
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

    # ==========================
    # Chargement du dataset
    # ==========================

    dataset = TradingDataset(DATASET_PATH)

    X_train, X_test, y_train, y_test = dataset.prepare()

    print("===== DATASET =====")
    print(f"Train : {X_train.shape}")
    print(f"Test  : {X_test.shape}")

    # ==========================
    # Feature selection : top 30
    # ==========================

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

    # Gestion du desequilibre : WAIT (classe 1) ~79%, BUY/SELL ~10% chacun
    count_wait = (y_train == 1).sum()
    count_signal = (y_train != 1).sum()
    scale_pos_weight = max(1.0, count_wait / max(count_signal, 1))

    print(f"\n===== CLASS WEIGHTS =====")
    print(f"WAIT      : {count_wait}")
    print(f"BUY/SELL  : {count_signal}")
    print(f"scale_pos_weight : {scale_pos_weight:.2f}")

    # Pour le multi-classe on utilise sample_weight au lieu de scale_pos_weight
    # Calcul du poids par echantillon pour compenser le desequilibre
    class_weights = {0: 1.0, 1: 1.0, 2: 1.0}
    if count_signal > 0:
        # WAIT (1) est la classe majoritaire, on la pondere moins
        class_weights[1] = count_signal / max(count_wait, 1)  # ~0.23
        # BUY (0) et SELL (2) sont minoritaires, on les pondere plus
        class_weights[0] = 1.0
        class_weights[2] = 1.0

    sample_weight = y_train.map(class_weights).values

    base_model = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
    )

    param_grid = {

        "n_estimators": randint(200, 800),

        "max_depth": randint(3, 10),

        "learning_rate": uniform(0.01, 0.20),

        "subsample": uniform(0.6, 0.4),

        "colsample_bytree": uniform(0.6, 0.4),

        "min_child_weight": randint(1, 10),

        "gamma": uniform(0, 2),

        "reg_alpha": uniform(0, 1),

        "reg_lambda": uniform(0.5, 2)
    }

    search = RandomizedSearchCV(

        estimator=base_model,

        param_distributions=param_grid,

        n_iter=50,

        scoring="f1_macro",

        cv=3,

        verbose=2,

        random_state=42,

        n_jobs=-1

    )

    print("\n=== Recherche des meilleurs parametres...")

    search.fit(
        X_train,
        y_train,
        sample_weight=sample_weight
    )

    model = search.best_estimator_

    print("\n===== MEILLEURS PARAMETRES =====")

    for k, v in search.best_params_.items():
        print(f"{k:<20} {v}")

    print(
        f"\nBest CV Score : {search.best_score_:.4f}"
    )

    # ==========================
    # Sauvegarde
    # ==========================

    os.makedirs("models", exist_ok=True)

    joblib.dump(
        model,
        MODEL_PATH
    )

    print("Modele sauvegarde :", MODEL_PATH)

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

    return model


if __name__ == "__main__":
    train()