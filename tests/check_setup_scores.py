import pandas as pd
from data.cleaner import DataCleaner
from features.generator import FeatureGenerator
from features.processor import FeatureProcessor
from labels.setup_detector import SetupDetector

df = pd.read_parquet("datasets/XAUUSD_15_100k.parquet")
print(f"Raw shape: {df.shape}")

cleaner = DataCleaner(df)
df = cleaner.run()

generator = FeatureGenerator(df)
df = generator.generate()

processor = FeatureProcessor(df)
df = processor.run()

detector = SetupDetector(df)
df = detector.compute_score()

print(f"Shape after features: {df.shape}")
print("\nSetup score distribution:")
print(df["setup_score"].describe())
print("\nSetup score counts:")
print(df["setup_score"].value_counts().sort_index().head(20))
print("\n% over 50:")
print((df["setup_score"] >= 50).mean() * 100)
