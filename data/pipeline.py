"""
Data Pipeline

Construit le DataFrame prêt pour le modèle ML.
"""

from data.downloader import DataDownloader
from features.generator import FeatureGenerator
from features.processor import FeatureProcessor


class DataPipeline:

    def __init__(self):

        self.downloader = DataDownloader()

    def run(
        self,
        bars=None
    ):

        df = self.downloader.download(
            bars=bars
        )

        df = FeatureGenerator(df).generate()

        df = FeatureProcessor(df).run()

        return df