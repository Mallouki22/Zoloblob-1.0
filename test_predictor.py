"""
Test rapide du Predictor avec les 30 features du modele.
"""
import sys
sys.path.insert(0, ".")
import joblib
import pandas as pd

from ml.predictor import Predictor

def main():
    # Charger le dataset (il contient toutes les features)
    df = pd.read_parquet("datasets/XAUUSD_ML_100k.parquet")
    print(f"Dataset : {len(df)} lignes")

    # Charger le modele pour connaitre les features attendus
    model = joblib.load("models/xgboost_gold.pkl")
    feature_names = model.get_booster().feature_names
    print(f"Modele attend {len(feature_names)} features")

    # Verifier que toutes les features existent dans le dataset
    missing = [f for f in feature_names if f not in df.columns]
    print(f"Features manquants : {missing if missing else 'aucun'}")

    if missing:
        print("ERREUR: le dataset ne contient pas tous les features du modele.")
        return

    # Tester le predict sur les 5 dernieres lignes
    predictor = Predictor()
    print("\n--- Predictions sur les 5 dernieres lignes ---")
    for i in range(5):
        row = df.tail(10 + i).head(1)
        # Simuler que c'est la derniere ligne
        sample = df.iloc[:-1].tail(1 + i)
        pred = predictor.predict(sample)
        print(f"  Signal={pred['signal']} confidence={pred['confidence']:.3f}")

    print("\n✅ Le Predictor fonctionne")

if __name__ == "__main__":
    main()
