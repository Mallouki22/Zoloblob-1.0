"""
LightGBM Model Wrapper
"""

import lightgbm as lgb
import joblib
from ml.base_model import BaseModel


class LightGBMModel(BaseModel):

    def __init__(self, **kwargs):
        self.model = lgb.LGBMClassifier(
            objective="multiclass",
            num_class=3,
            metric="multi_logloss",
            random_state=42,
            n_jobs=-1,
            verbose=-1,
            **kwargs
        )

    def train(self, X, y):
        self.model.fit(X, y)

    def predict(self, X):
        return self.model.predict(X)

    def predict_proba(self, X):
        return self.model.predict_proba(X)

    def save(self, path):
        joblib.dump(self.model, path)

    def load(self, path):
        self.model = joblib.load(path)

