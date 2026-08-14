"""
Trading Predictor

Predicteur ensembliste qui combine XGBoost, LightGBM et Random Forest
pour des predictions plus robustes.
"""

import joblib
import numpy as np


class Predictor:

    def __init__(self):
        # Modele principal XGBoost
        self.model = joblib.load(
            "models/xgboost_gold.pkl"
        )

        # Modeles secondaires (optionnels, charges s'ils existent)
        self.lgb_model = None
        self.rf_model = None

        try:
            self.lgb_model = joblib.load("models/lightgbm_gold.pkl")
            print("Enemble: LightGBM charge")
        except Exception:
            print("Ensemble: LightGBM non disponible, XGBoost seulement")

        try:
            self.rf_model = joblib.load("models/rf_gold.pkl")
            print("Ensemble: Random Forest charge")
        except Exception:
            print("Ensemble: Random Forest non disponible")

        # Poids pour l'ensemble (XGBoost, LightGBM, RF)
        self.weights = [0.5, 0.3, 0.2]

        # Mapping des classes
        self.mapping = {
            0: "SELL",
            1: "WAIT",
            2: "BUY"
        }

    def _get_features(self, model, df):
        """Retourne le sous-DataFrame avec les features exactes du modele."""
        try:
            feature_names = model.get_booster().feature_names
        except Exception:
            feature_names = getattr(model, "feature_names_in_", None)

        if feature_names is None:
            return df

        missing = [
            f for f in feature_names
            if f not in df.columns
        ]
        if missing:
            raise ValueError(
                "Features manquants pour la prediction : "
                f"{missing}"
            )
        return df[list(feature_names)]

    def predict(self, df):
        last = df.tail(1)
        atr_val = float(last["ATR"].iloc[0]) if "ATR" in last.columns else 0.0
        close_val = float(last["close"].iloc[0])
        time_val = last["time"].iloc[0] if "time" in last.columns else None

        # Chaque modele recoit SES propres features pour eviter le mismatch.
        xgb_input = self._get_features(self.model, last)
        pred_xgb = self.model.predict(xgb_input)[0]
        proba_xgb = self.model.predict_proba(xgb_input)[0]

        if self.lgb_model is not None and self.rf_model is not None:
            lgb_input = self._get_features(self.lgb_model, last)
            rf_input = self._get_features(self.rf_model, last)

            proba_lgb = self.lgb_model.predict_proba(lgb_input)[0]
            proba_rf = self.rf_model.predict_proba(rf_input)[0]

            w_xgb, w_lgb, w_rf = self.weights
            total_w = w_xgb + w_lgb + w_rf

            proba_ensemble = (
                (proba_xgb * w_xgb + proba_lgb * w_lgb + proba_rf * w_rf)
                / total_w
            )
            prediction = int(np.argmax(proba_ensemble))
            confidence = float(np.max(proba_ensemble))
        else:
            prediction = int(pred_xgb)
            confidence = float(np.max(proba_xgb))

        return {
            "signal": self.mapping[prediction],
            "confidence": float(confidence),
            "price": close_val,
            "atr": atr_val,
            "time": time_val
        }
