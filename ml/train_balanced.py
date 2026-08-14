"""
XGBoost Balanced Training

Re-entraine le modele XGBoost avec un equilibrage renforce des classes
pour que le modele produise des signaux BUY/SELL directionnels au lieu
de WAIT en permanence.

Classes (mapping datset) :
    0 = SELL, 1 = WAIT, 2 = BUY

Le probleme actuel : le modele predit WAIT ~100% du temps car la classe
WAIT est massivement majoritaire. On renforce le poids des classes SELL
(0) et BUY (2) pour que le modele ose prendre des decisions.
"""

import os
import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score
)
from xgboost import XGBClassifier

from ml.dataset import TradingDataset


MODEL_PATH = "models/xgboost_gold.pkl"
DATASET_PATH = "datasets/XAUUSD_ML_100k.parquet"

# Poids renforces pour les classes directionnelles
# WAIT (1) reste a 1.0, SELL (0) et BUY (2) sont fortement ponderes
CLASS_WEIGHTS = {0: 3.0, 1: 1.0, 2: 3.0}


def train():

    # ==========================
    # Chargement du dataset
    # ==========================
    dataset = TradingDataset(DATASET_PATH)
    X_train, X_test, y_train, y_test = dataset.prepare()

    print("\n===== DATASET =====")
    print(f"Train : {X_train.shape}  Test : {X_test.shape}")

    # Distribution des classes
    print("\n===== DISTRIBUTION DES CLASSES (train) =====")
    counts = y_train.value_counts().sort_index()
    for cls, cnt in counts.items():
        name = {0: "SELL", 1: "WAIT", 2: "BUY"}[cls]
        print(f"  {name} ({cls}) : {cnt}  ({cnt/len(y_train)*100:.1f}%)")

    # ==========================
    # Feature selection : top 30
    # ==========================
    probe = XGBClassifier(
        n_estimators=100, max_depth=6,
        random_state=42, n_jobs=-1, eval_metric="mlogloss"
    )
    probe.fit(X_train, y_train)

    importance = sorted(
        zip(X_train.columns, probe.feature_importances_),
        key=lambda x: x[1], reverse=True
    )
    top_features = [f for f, _ in importance[:30]]

    print("\n===== TOP 30 FEATURES =====")
    for feature, score in importance[:30]:
        print(f"{feature:<24} {score:.4f}")

    X_train = X_train[top_features]
    X_test = X_test[top_features]

    # ==========================
    # Sample weights (equilibrage renforce)
    # ==========================
    sample_weight = y_train.map(CLASS_WEIGHTS).values
    print("\n===== CLASS WEIGHTS (renforces) =====")
    for cls, w in CLASS_WEIGHTS.items():
        name = {0: "SELL", 1: "WAIT", 2: "BUY"}[cls]
        print(f"  {name} ({cls}) : {w}")

    # ==========================
    # Modele avec des hyperparametres plus stables
    # ==========================
    model = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1,
        n_estimators=400,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=3,
        reg_lambda=1.0,
    )

    print("\n=== Entrainement du modele equilibre...")
    model.fit(X_train, y_train, sample_weight=sample_weight)

    # ==========================
    # Sauvegarde
    # ==========================
    os.makedirs("models", exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print("Modele sauvegarde :", MODEL_PATH)

    # ==========================
    # Evaluation
    # ==========================
    predictions = model.predict(X_test)
    proba = model.predict_proba(X_test)

    print("\n===== ACCURACY =====")
    print(f"{accuracy_score(y_test, predictions):.4f}")

    print("\n===== CLASSIFICATION REPORT =====")
    print(classification_report(y_test, predictions))

    print("\n===== CONFUSION MATRIX =====")
    print(confusion_matrix(y_test, predictions))

    # Distribution des predictions sur le test
    print("\n===== DISTRIBUTION DES PREDICTIONS (test) =====")
    pred_counts = pd.Series(predictions).value_counts().sort_index()
    for cls, cnt in pred_counts.items():
        name = {0: "SELL", 1: "WAIT", 2: "BUY"}[cls]
        print(f"  {name} ({cls}) : {cnt}  ({cnt/len(predictions)*100:.1f}%)")

    # Bonus : distribution des predictions sur le TRAIN
    pred_train = model.predict(X_train)
    print("\n===== DISTRIBUTION DES PREDICTIONS (train) =====")
    pred_counts = pd.Series(pred_train).value_counts().sort_index()
    for cls, cnt in pred_counts.items():
        name = {0: "SELL", 1: "WAIT", 2: "BUY"}[cls]
        print(f"  {name} ({cls}) : {cnt}  ({cnt/len(pred_train)*100:.1f}%)")

    return model


if __name__ == "__main__":
    train()
