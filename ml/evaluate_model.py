"""
Evaluation du modele XGBoost (sans setup_score)
"""

import joblib
from sklearn.metrics import (
    classification_report,
    accuracy_score,
    confusion_matrix
)
from ml.dataset import TradingDataset


def main():

    # Charger le modele
    model = joblib.load("models/xgboost_gold.pkl")

    # Recuperer les features utilisees par le modele
    if hasattr(model, "feature_names_in_"):
        features = list(model.feature_names_in_)
    else:
        raise ValueError("Le modele n'a pas de feature_names_in_")

    print(f"Modele : XGBClassifier")
    print(f"Features utilisees : {len(features)}")
    print(f"setup_score present : {'setup_score' in features}")

    # Charger le dataset
    dataset = TradingDataset("datasets/XAUUSD_ML_100k.parquet")
    _, X_test, _, y_test = dataset.prepare()

    # Selectionner les memes features
    X_test = X_test[features]

    print(f"\nTest set : {X_test.shape}")

    # Predictions
    preds = model.predict(X_test)

    print("\n===== ACCURACY =====")
    print(f"{accuracy_score(y_test, preds):.4f}")

    print("\n===== CLASSIFICATION REPORT =====")
    print(
        classification_report(
            y_test,
            preds,
            target_names=["BUY", "WAIT", "SELL"]
        )
    )

    print("\n===== CONFUSION MATRIX =====")
    print(
        confusion_matrix(
            y_test,
            preds
        )
    )

    # Statistiques utiles pour le trading
    cm = confusion_matrix(y_test, preds)

    # Precision sur les signaux (BUY=0, SELL=2)
    n_buy = (y_test == 0).sum()
    n_sell = (y_test == 2).sum()
    n_wait = (y_test == 1).sum()

    buy_pred = (preds == 0).sum()
    sell_pred = (preds == 2).sum()

    print("\n===== TRADING STATS =====")
    print(f"Vrais BUY      : {n_buy}")
    print(f"Vrais SELL     : {n_sell}")
    print(f"Vrais WAIT     : {n_wait}")
    print(f"Predits BUY    : {buy_pred}")
    print(f"Predits SELL   : {sell_pred}")
    print(f"% BUY predits  : {buy_pred/len(preds)*100:.2f}%")
    print(f"% SELL predits : {sell_pred/len(preds)*100:.2f}%")


if __name__ == "__main__":
    main()

