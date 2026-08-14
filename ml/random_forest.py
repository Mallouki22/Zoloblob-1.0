"""
Random Forest Model Wrapper
"""

from sklearn.ensemble import RandomForestClassifier
import joblib
from ml.base_model import BaseModel


class RandomForestModel(BaseModel):

    def __init__(self, **kwargs):
        self.model = RandomForestClassifier(
            random_state=42,
            n_jobs=-1,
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

