"""
Test complet : backtest + evaluation
Sauvegarde les resultats dans un fichier pour les lire
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Rediriger stdout vers un fichier
log_file = "logs/backtest_result.txt"
os.makedirs("logs", exist_ok=True)

with open(log_file, "w", encoding="utf-8") as f:
    # Capturer tout le print
    import contextlib

    class Tee:
        def __init__(self, *files):
            self.files = files
        def write(self, obj):
            for f in self.files:
                f.write(obj)
                f.flush()
        def flush(self):
            for f in self.files:
                f.flush()

    with open(log_file, "a", encoding="utf-8") as log:
        sys.stdout = Tee(sys.stdout, log)
        sys.stderr = Tee(sys.stderr, log)

        import joblib
        import numpy as np
        from ml.dataset import TradingDataset
        from backtest.engine import BacktestEngine
        from ml.evaluator import ModelEvaluator

        print("=" * 60)
        print("        TEST BACKTEST COMPLET")
        print("=" * 60)

        # 1. Charger dataset
        print("\n[1/5] Chargement du dataset...")
        dataset = TradingDataset("datasets/XAUUSD_ML_100k.parquet")
        X_train, X_test, y_train, y_test = dataset.prepare()
        print(f"[OK] Train: {len(X_train)} | Test: {len(X_test)}")

        # 2. Charger modele
        print("\n[2/5] Chargement du modele XGBoost...")
        model = joblib.load("models/xgboost_gold.pkl")
        print("[OK] Modele charge")

        # Aligner X_test sur les features attendues par le modele
        model_features = list(getattr(model, "feature_names_in_", X_test.columns))
        missing = [f for f in model_features if f not in X_test.columns]
        if missing:
            print(f"[ERR] Features manquantes dans X_test: {missing}")
            raise SystemExit(1)
        X_test = X_test[model_features].copy()
        print(f"[OK] Alignement features: {len(model_features)} colonnes")

        # 3. Predictions
        print("\n[3/5] Generation des predictions...")
        proba = model.predict_proba(X_test)
        confidence = np.max(proba, axis=1)
        predictions = model.predict(X_test)

        print(f"\nConfidence - Moyenne: {confidence.mean():.3f}")
        print(f"            Max: {confidence.max():.3f}")
        print(f"            Min: {confidence.min():.3f}")

        # Distribution avant filtre
        print(f"\nDistribution avant filtre (confiance > 40%):")
        for label, name in [(0, "SELL"), (1, "WAIT"), (2, "BUY")]:
            count = np.sum(predictions == label)
            print(f"   {name}: {count}")

        # Filtrer a 40%
        predictions_filtered = predictions.copy()
        predictions_filtered[confidence < 0.40] = 1  # WAIT

        print(f"\nDistribution APRES filtre 40%:")
        for label, name in [(0, "SELL"), (1, "WAIT"), (2, "BUY")]:
            count = np.sum(predictions_filtered == label)
            print(f"   {name}: {count}")

        # 4. Backtest
        print("\n" + "=" * 60)
        print("        EXECUTION DU BACKTEST")
        print("=" * 60)

        df_test = X_test.copy()
        engine = BacktestEngine(
            df_test,
            predictions_filtered,
            confidence,
            capital=160,
            risk=0.01,
            atr_multiplier=1.5,
            reward_ratio=2,
            confidence_threshold=0.35,
            max_buy_positions=3,
            max_sell_positions=3,
        )

        results = engine.run()

        # 5. Evaluation
        print("\n" + "=" * 60)
        print("        RESULTATS DETAILLES")
        print("=" * 60)

        evaluator = ModelEvaluator(results)
        summary = evaluator.summary()

        if isinstance(summary, dict):
            for key, value in summary.items():
                print(f"   {key}: {value}")
        else:
            print(f"   {summary}")

        if not results.empty:
            print(f"\nDetail des trades:")
            print(f"   Profit total: {results['profit'].sum():.2f}$")
            print(f"   Profit moyen: {results['profit'].mean():.2f}$")
            print(f"   Plus gros gain: {results['profit'].max():.2f}$")
            print(f"   Plus grosse perte: {results['profit'].min():.2f}$")

            # Trades gagnants vs perdants
            winners = results[results['profit'] > 0]
            losers = results[results['profit'] <= 0]
            print(f"\n[OK] Trades gagnants: {len(winners)}")
            print(f"[!] Trades perdants: {len(losers)}")

            if len(losers) > 0:
                print(f"\n[!] Pertes consecutives possibles:")
                # Verifier si le risk manager arrete apres 3 pertes
                consecutive_losses = 0
                for profit in results['profit']:
                    if profit <= 0:
                        consecutive_losses += 1
                    else:
                        consecutive_losses = 0
                print(f"   Max pertes consecutives: {consecutive_losses}")

        print("\n" + "=" * 60)
        print("        TEST TERMINE")
        print("=" * 60)

# Restaurer stdout
sys.stdout = sys.__stdout__
sys.stderr = sys.__stderr__

print(f"\n[OK] Resultats sauvegardes dans: logs/backtest_result.txt")
print("   Pour lire: Get-Content logs/backtest_result.txt")

