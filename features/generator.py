"""
Feature Generator

Ajoute toutes les features techniques.
"""

from features.trend import add_trend_features
from features.momentum import add_momentum_features
from features.volatility import add_volatility_features
from indicators.volume import add_volume_features
from indicators.patterns import PatternDetector



class FeatureGenerator:


    def __init__(self, df):

        self.df = df.copy()



    def generate(self):

        print("\n===== FEATURE ENGINEERING =====")


        print("Ajout des indicateurs de tendance...")
        self.df = add_trend_features(self.df)


        print("Ajout des indicateurs de momentum...")
        self.df = add_momentum_features(self.df)


        print("Ajout de la volatilite...")
        self.df = add_volatility_features(self.df)


        print("Ajout des indicateurs de volume...")
        self.df = add_volume_features(self.df)


        print("Ajout des patterns bougies...")
        detector = PatternDetector(self.df)
        self.df = detector.add_pattern_features()


        return self.df
