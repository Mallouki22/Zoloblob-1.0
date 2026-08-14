"""
Volume Score

Analyse les indicateurs de volume pour confirmer (ou infirmer) le signal.
Un mouvement de prix accompagne d'un volume eleve est plus credible qu'un
mouvement a volume faible.

Utilise les features de volume deja presentes dans le DataFrame :
    - Volume_ratio  : volume actuel / volume moyen (20 periodes)
    - MFI           : Money Flow Index (14)
    - OBV           : On-Balance Volume
    - VWAP          : Volume Weighted Average Price

Score entre 0.0 et 1.0 :
    1.0  -> volume confirme fortement le signal
    0.7  -> volume confirme le signal
    0.5  -> volume neutre (donnees insuffisantes)
    0.3  -> volume contredit le signal
    0.0  -> volume contredit fortement le signal
"""

import pandas as pd

from config.settings import VOLUME_ENABLED


class VolumeScore:

    def __init__(self):
        self.enabled = VOLUME_ENABLED

    @staticmethod
    def _safe_float(value):
        """Convertit une valeur en float, NaN/-inf -> None."""
        try:
            v = float(value)
            if v != v or v in (float("inf"), float("-inf")):
                return None
            return v
        except Exception:
            return None

    def _check_columns(self, df):
        """Verifie quelles colonnes volume sont disponibles."""
        cols = set(df.columns)
        return {
            "volume_ratio": "Volume_ratio" in cols,
            "mfi": "MFI" in cols,
            "obv": "OBV" in cols,
            "vwap": "VWAP" in cols,
            "tick_volume": ("tick_volume" in cols or "volume" in cols),
        }

    def score(self, df, signal):
        """
        Score de volume pour le signal.

        df     : DataFrame avec les features volume
        signal : "BUY" | "SELL" | "WAIT"

        Retourne: (score 0.0-1.0, infos_dict)
        """
        if not self.enabled:
            return 1.0, {"enabled": False}

        if df is None or len(df) < 2:
            return 0.5, {"available": False, "reason": "pas de donnees"}

        info = {"available": True}
        cols = self._check_columns(df)
        info["columns"] = cols

        if signal == "WAIT":
            return 0.5, info

        # --- Volume ratio (volume actuel vs moyenne) ---
        # Le ratio de volume n'indique pas la direction : un volume eleve
        # rend simplement le mouvement plus credible. On l'utilise comme
        # multiplicateur neutre (0.5 de base) : la direction vient des
        # indicateurs directionnels (MFI, OBV, VWAP).
        sub_scores = []

        if cols["volume_ratio"]:
            vr = self._safe_float(df["Volume_ratio"].iloc[-1])
            if vr is not None:
                info["volume_ratio"] = round(vr, 3)
                # Forte activite = mouvement credible (neutre directionnel)
                if vr >= 1.5:
                    sub_scores.append(0.5)
                elif vr >= 1.2:
                    sub_scores.append(0.5)
                elif vr >= 0.9:
                    sub_scores.append(0.5)
                elif vr >= 0.7:
                    sub_scores.append(0.4)
                else:
                    sub_scores.append(0.3)

        # --- MFI (Money Flow Index) ---
        if cols["mfi"]:
            mfi = self._safe_float(df["MFI"].iloc[-1])
            if mfi is not None:
                info["mfi"] = round(mfi, 1)
                # MFI > 80 = surachat, MFI < 20 = survente
                if mfi > 80:
                    # Suralt : BUY penalise, SELL confirme
                    sub_scores.append(0.8 if signal == "SELL" else 0.2)
                elif mfi < 20:
                    # Survente : SELL penalise, BUY confirme
                    sub_scores.append(0.8 if signal == "BUY" else 0.2)
                elif mfi >= 55:
                    # Pression acheteuse
                    sub_scores.append(0.7 if signal == "BUY" else 0.4)
                elif mfi <= 45:
                    # Pression vendeuse
                    sub_scores.append(0.7 if signal == "SELL" else 0.4)
                else:
                    sub_scores.append(0.5)

        # --- OBV (On-Balance Volume) ---
        if cols["obv"]:
            obv_series = df["OBV"].dropna()
            if len(obv_series) >= 2:
                obv_last = self._safe_float(obv_series.iloc[-1])
                obv_prev = self._safe_float(obv_series.iloc[-2])
                if obv_last is not None and obv_prev is not None:
                    obv_up = obv_last > obv_prev
                    info["obv_up"] = obv_up
                    if signal == "BUY":
                        sub_scores.append(0.8 if obv_up else 0.3)
                    else:
                        sub_scores.append(0.8 if not obv_up else 0.3)

        # --- VWAP (position du prix vs VWAP) ---
        if cols["vwap"]:
            close = self._safe_float(df["close"].iloc[-1])
            vwap = self._safe_float(df["VWAP"].iloc[-1])
            if close is not None and vwap is not None and vwap > 0:
                above = close > vwap
                info["above_vwap"] = above
                if signal == "BUY":
                    sub_scores.append(0.75 if above else 0.35)
                else:
                    sub_scores.append(0.75 if not above else 0.35)

        if not sub_scores:
            return 0.5, info

        score = sum(sub_scores) / len(sub_scores)
        return round(score, 3), info

