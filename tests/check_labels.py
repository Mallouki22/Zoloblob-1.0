import pandas as pd

df = pd.read_parquet("datasets/XAUUSD_ML_100k.parquet")
print(f"Shape: {df.shape}")
print("\nTarget distribution:")
print(df["target"].value_counts())
print("\nTarget %:")
print(df["target"].value_counts(normalize=True).mul(100).round(2))
