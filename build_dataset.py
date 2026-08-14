import pandas as pd

from data.cleaner import DataCleaner
from features.generator import FeatureGenerator
from features.processor import FeatureProcessor
from ml.labeler import LabelGenerator
from labels.setup_detector import SetupDetector


def main():

    print("📂 Chargement du dataset...")

    df = pd.read_parquet(
        "datasets/XAUUSD_15_100k.parquet"
    )

    print("Lignes :", len(df))

    cleaner = DataCleaner(df)
    df = cleaner.run()

    generator = FeatureGenerator(df)
    df = generator.generate()

    processor = FeatureProcessor(df)
    df = processor.run()
    detector = SetupDetector(df)

    df = detector.compute_score()
    labeler = LabelGenerator(
        df,
        lookahead=30,
        atr_multiplier=1.5,
        reward_ratio=2.0,
        setup_min_score=50
    )
    df = labeler.generate()

    print("\n===== TARGET =====")
    print(df["target"].value_counts())

    df.to_parquet(
        "datasets/XAUUSD_ML_100k.parquet",
        index=False
    )

    print("\n✅ Dataset ML sauvegardé")
    print(df.shape)


if __name__ == "__main__":
    main()
