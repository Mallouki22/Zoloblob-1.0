"""
Diagnostic : distribution des predictions du modele sur le dataset.
Montre si le modele predit autre chose que WAIT.
Utilise ASCII pur pour eviter les problemes d'encodage Windows.
"""
import sys
import numpy as np
import pandas as pd

from ml.predictor import Predictor

OUT = "diag_pred_out.txt"


def log(msg):
    with open(OUT, "a", encoding="ascii", errors="replace") as f:
        f.write(msg + "\n")
    print(msg)


def main():
    with open(OUT, "w", encoding="ascii", errors="replace") as f:
        f.write("")

    df = pd.read_parquet("datasets/XAUUSD_ML_100k.parquet")
    log(f"Dataset: {len(df)} lignes")

    predictor = Predictor()

    signals = {}
    confidences = []

    step = 100
    n = len(df)
    for i in range(500, n, step):
        sample = df.iloc[:i].tail(1)
        try:
            pred = predictor.predict(sample)
            sig = pred["signal"]
            signals[sig] = signals.get(sig, 0) + 1
            confidences.append(pred["confidence"])
        except Exception as e:
            log(f"Erreur a la ligne {i}: {e}")
            break

    log("\n===== DISTRIBUTION DES SIGNALS =====")
    total = sum(signals.values())
    for sig, cnt in signals.items():
        log(f"  {sig} : {cnt}  ({cnt/total*100:.1f}%)")

    if confidences:
        log("\n===== CONFIDENCE =====")
        log(f"  Moyenne : {np.mean(confidences):.3f}")
        log(f"  Max     : {np.max(confidences):.3f}")
        log(f"  Min     : {np.min(confidences):.3f}")


if __name__ == "__main__":
    main()
