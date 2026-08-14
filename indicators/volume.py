"""
Volume indicators
"""

import pandas_ta as ta


def add_volume_features(df):
    """
    Ajoute les indicateurs de volume.
    """
    df = df.copy()

    if "tick_volume" not in df.columns and "volume" not in df.columns:
        print("Aucune colonne volume trouvee, skipping volume indicators")
        return df

    vol_col = "tick_volume" if "tick_volume" in df.columns else "volume"

    # Money Flow Index (MFI)
    try:
        mfi = ta.mfi(
            high=df["high"],
            low=df["low"],
            close=df["close"],
            volume=df[vol_col],
            length=14
        )
        if mfi is not None:
            df["MFI"] = mfi
    except Exception:
        pass

    # On-Balance Volume (OBV)
    try:
        obv = ta.obv(
            close=df["close"],
            volume=df[vol_col]
        )
        if obv is not None:
            df["OBV"] = obv
    except Exception:
        pass

    # Volume Profile / Volume SMA
    try:
        df["Volume_SMA"] = df[vol_col].rolling(window=20).mean()
        df["Volume_ratio"] = df[vol_col] / df["Volume_SMA"]
        df["Volume_ratio"] = df["Volume_ratio"].clip(0, 10)
    except Exception:
        pass

    # Ease of Movement (EOM)
    try:
        dm = ((df["high"] + df["low"]) / 2) - (
            (df["high"].shift(1) + df["low"].shift(1)) / 2
        )
        br = (df["volume"] if "volume" in df.columns else df[vol_col]) / 1000000
        df["EOM"] = dm / br
        df["EOM"] = df["EOM"].replace([float("inf"), -float("inf")], 0)
    except Exception:
        pass

    # Volume Weighted Average Price (VWAP)
    try:
        df["VWAP"] = (
            (df["close"] * (df["volume"] if "volume" in df.columns else df[vol_col])).cumsum()
            / (df["volume"] if "volume" in df.columns else df[vol_col]).cumsum()
        )
    except Exception:
        pass

    return df

