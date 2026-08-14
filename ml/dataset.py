"""
Dataset preparation for ML
"""

import pandas as pd


class TradingDataset:


    def __init__(self, path):

        self.path = path



    def load(self):

        df = pd.read_parquet(
            self.path
        )


        return df



    def prepare(self, drop_setup_score=True):

        df = self.load()
        print("\n===== COLONNES DATASET =====")
        print(df.columns.tolist())
        print(df.dtypes)

        drop_cols = ["target", "time"]

        # setup_score est un score derive qui domine le modele
        # (47.6% d'importance). On le retire des features d'entrainement
        # pour que le modele apprenne des indicateurs bruts, en phase
        # avec le pipeline live (qui ne genere pas setup_score).
        if drop_setup_score:
            drop_cols.append("setup_score")

        X = df.drop(
            columns=drop_cols,
            errors="ignore"
        )


        y = df["target"]
# XGBoost nécessite des classes 0,1,2

        y = y.map({
            -1: 0,
            0: 1,
            1: 2
        })

        # Split temporel 80/20

        split = int(
            len(df) * 0.8
        )


        X_train = X.iloc[:split]
        X_test = X.iloc[split:]


        y_train = y.iloc[:split]
        y_test = y.iloc[split:]

        print("\n===== FEATURES =====")
        print(X.columns.tolist())
        print(X.dtypes)
        return (
            X_train,
            X_test,
            y_train,
            y_test
        )

