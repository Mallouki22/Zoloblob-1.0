"""
Diagnostic du modele : distribution des predictions et confiances.
Affiche combien de fois le modele sort BUY/SELL/WAIT et a quelle
frequence la confiance depasse les seuils de trading.
"""
import sys
sys.path.insert(0, ".")
import joblib
import numpy as np
import pandas as pd

mapping = {0: "SELL", 1: "WAIT", 2: "BUY"}

def main():
    print("=" * 60)
    print("  DIAGNOSTIC DU MODELE XGBoost")
    print("=" * 60)

    # 1. Charger le modele
    model = joblib.load("models/xgboost_gold.pkl")
    print("\nModele : models/xgboost_gold.pkl")

    # 2. Charger les donnees
    df = pd.read_parquet("datasets/XAUUSD_ML_100k.parquet")
    print(f"Donnees : {len(df)} lignes")

    cols = [c for c in df.columns if c != "time"]
    X = df[cols].dropna()
    print(f"Lignes valides (sans NaN) : {len(X)}")

    # 3. Predictions
    preds = model.predict(X)
    proba = model.predict_proba(X)

    # 4. Distribution des classes
    print("\n--- DISTRIBUTION DES PREDICTIONS ---")
    for cls in sorted(mapping):
        n = int(np.sum(preds == cls))
        pct = 100.0 * n / len(preds)
        print(f"  {mapping[cls]:<6} : {n:>6}  ({pct:.2f}%)")

    # 5. Confiances par classe
    print("\n--- CONFIDENCE MAX PAR CLASSE ---")
    # proba shape (n, 3) -> colonnes [0=SELL,1=WAIT,2=BUY]
    for cls in sorted(mapping):
        idx = cls
        mask = preds == cls
        if mask.sum() == 0:
            print(f"  {mapping[cls]:<6} : aucune prediction")
            continue
        conf = proba[mask, idx]
        print(f"  {mapping[cls]:<6} : mean={conf.mean():.3f} "
              f"max={conf.max():.3f} min={conf.min():.3f}")

    # 6. Combien de signaux exploitables (BUY/SELL avec confiance > 0.7)
    print("\n--- SIGNALS EXPLOITABLES (BUY/SELL conf>0.70) ---")
    for thresh in [0.70, 0.80, 0.90]:
        n = 0
        for i in range(len(preds)):
            cls = int(preds[i])
            if cls == 1:  # WAIT
                continue
            if proba[i, cls] >= thresh:
                n += 1
        print(f"  conf>={thresh}: {n}  ({100.0*n/len(preds):.2f}%)")

    # 7. Conclusion
    n_wait = int(np.sum(preds == 1))
    wait_pct = 100.0 * n_wait / len(preds)
    print("\n" + "=" * 60)
    print("  CONCLUSION")
    print("=" * 60)
    if wait_pct > 90:
        print(f"  Le modele predit WAIT {wait_pct:.1f}% du temps.")
        print("  -> Le bot ne pourra quasi jamais trader.")
        print("  -> Il faut RETRAINER le modele (rebalancer les classes).")
    else:
        print(f"  Le modele predit WAIT {wait_pct:.1f}% du temps.")
        print("  -> Le bot peut trader, mais rarement.")
    print("=" * 60)


if __name__ == "__main__":
    main()
