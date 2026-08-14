"""
Multi-Model Training

Entraine XGBoost, LightGBM et Random Forest
pour creer un ensemble robuste.
"""

import os
import joblib
import numpy as np
from scipy.stats import randint, uniform

from sklearn.model_selection import RandomizedSearchCV
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score
)

from ml.dataset import TradingDataset
from config.settings import (
    DATASET_PATH,
    MODEL_PATH_XGB,
    MODEL_PATH_LGB,
    MODEL_PATH_RF
)


def train_xgboost(X_train, y_train, X_test, y_test):
    """Entraine et optimise XGBoost."""
    print("\n" + "=" * 50)
    print("XGBoost Training")
    print("=" * 50)

    base_model = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=-1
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
        n_iter=30,
        scoring="accuracy",
        cv=3,
        verbose=1,
        random_state=42,
        n_jobs=1
    )

    search.fit(X_train, y_train)
    model = search.best_estimator_

    print(f"Best CV Score: {search.best_score_:.4f}")
    predictions = model.predict(X_test)
    print(f"Test Accuracy: {accuracy_score(y_test, predictions):.4f}")

    return model


def train_lightgbm(X_train, y_train, X_test, y_test):
    """Entraine et optimise LightGBM."""
    print("\n" + "=" * 50)
    print("LightGBM Training")
    print("=" * 50)

    base_model = LGBMClassifier(
        objective="multiclass",
        num_class=3,
        metric="multi_logloss",
        random_state=42,
        n_jobs=-1,
        verbose=-1
    )

    param_grid = {
        "n_estimators": randint(100, 500),
        "max_depth": randint(3, 12),
        "learning_rate": uniform(0.01, 0.20),
        "subsample": uniform(0.6, 0.4),
        "colsample_bytree": uniform(0.6, 0.4),
        "min_child_weight": randint(1, 10),
        "reg_alpha": uniform(0, 1),
        "reg_lambda": uniform(0.5, 2),
        "num_leaves": randint(15, 60)
    }

    search = RandomizedSearchCV(
        estimator=base_model,
        param_distributions=param_grid,
        n_iter=20,
        scoring="accuracy",
        cv=3,
        verbose=1,
        random_state=42,
        n_jobs=1
    )

    search.fit(X_train, y_train)
    model = search.best_estimator_

    print(f"Best CV Score: {search.best_score_:.4f}")
    predictions = model.predict(X_test)
    print(f"Test Accuracy: {accuracy_score(y_test, predictions):.4f}")

    return model


def train_random_forest(X_train, y_train, X_test, y_test):
    """Entraine et optimise Random Forest."""
    print("\n" + "=" * 50)
    print("Random Forest Training")
    print("=" * 50)

    base_model = RandomForestClassifier(
        random_state=42,
        n_jobs=-1
    )

    param_grid = {
        "n_estimators": randint(100, 500),
        "max_depth": randint(5, 20),
        "min_samples_split": randint(2, 20),
        "min_samples_leaf": randint(1, 10),
        "max_features": uniform(0.3, 0.7)
    }

    search = RandomizedSearchCV(
        estimator=base_model,
        param_distributions=param_grid,
        n_iter=20,
        scoring="accuracy",
        cv=3,
        verbose=1,
        random_state=42,
        n_jobs=1
    )

    search.fit(X_train, y_train)
    model = search.best_estimator_

    print(f"Best CV Score: {search.best_score_:.4f}")
    predictions = model.predict(X_test)
    print(f"Test Accuracy: {accuracy_score(y_test, predictions):.4f}")

    return model


def ensemble_predict(models, X):
    """Prediction ensembliste par vote pondere."""
    predictions = []
    weights = [0.5, 0.3, 0.2]  # XGB, LGB, RF

    for i, model in enumerate(models):
        pred = model.predict(X)
        predictions.append(pred * weights[i])

    # Vote pondere
    final_pred = np.sum(predictions, axis=0)
    final_pred = np.round(final_pred).astype(int)
    final_pred = np.clip(final_pred, 0, 2)

    return final_pred


def main():
    # Charger dataset
    print("Chargement du dataset...")
    dataset = TradingDataset(DATASET_PATH)
    X_train, X_test, y_train, y_test = dataset.prepare()

    print(f"Train: {X_train.shape}")
    print(f"Test: {X_test.shape}")
    print(f"Classes train: {y_train.value_counts().to_dict()}")

    # Creer le repertoire models
    os.makedirs("models", exist_ok=True)

    # Entrainer XGBoost
    xgb_model = train_xgboost(X_train, y_train, X_test, y_test)
    joblib.dump(xgb_model, MODEL_PATH_XGB)
    print(f"Modele XGBoost sauvegarde: {MODEL_PATH_XGB}")

    # Entrainer LightGBM
    lgb_model = train_lightgbm(X_train, y_train, X_test, y_test)
    joblib.dump(lgb_model, MODEL_PATH_LGB)
    print(f"Modele LightGBM sauvegarde: {MODEL_PATH_LGB}")

    # Entrainer Random Forest
    rf_model = train_random_forest(X_train, y_train, X_test, y_test)
    joblib.dump(rf_model, MODEL_PATH_RF)
    print(f"Modele RF sauvegarde: {MODEL_PATH_RF}")

    # Evaluation individuelle
    print("\n" + "=" * 50)
    print("Evaluation Individuelle")
    print("=" * 50)

    models = [xgb_model, lgb_model, rf_model]
    names = ["XGBoost", "LightGBM", "RandomForest"]

    for name, model in zip(names, models):
        pred = model.predict(X_test)
        acc = accuracy_score(y_test, pred)
        print(f"\n{name}:")
        print(f"Accuracy: {acc:.4f}")
        print(classification_report(y_test, pred, target_names=["SELL", "WAIT", "BUY"]))

    # Evaluation ensemble
    print("\n" + "=" * 50)
    print("Evaluation Ensemble (poids: 0.5, 0.3, 0.2)")
    print("=" * 50)

    ensemble_pred = ensemble_predict(models, X_test)
    ensemble_acc = accuracy_score(y_test, ensemble_pred)
    print(f"Ensemble Accuracy: {ensemble_acc:.4f}")
    print(classification_report(y_test, ensemble_pred, target_names=["SELL", "WAIT", "BUY"]))
    print(confusion_matrix(y_test, ensemble_pred))

    print("\nEntrainement termine!")


if __name__ == "__main__":
    main()

