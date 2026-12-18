import os
from typing import Dict, List, Union

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer


class AnomalyDetector:
    def __init__(self):
        self.model_name = os.getenv("ANOMALY_MODEL", "isolation").lower()
        self.threshold = float(os.getenv("ANOMALY_THRESHOLD", "-0.2"))
        self.vectorizer = TfidfVectorizer(max_features=200, stop_words="english")
        self.model = None

    def featurize(self, messages: List[str]) -> np.ndarray:
        if not messages:
            return np.zeros((0, 1), dtype=float)
        return self.vectorizer.fit_transform(messages).toarray()

    def fit(self, messages: List[str]):
        embeddings = self.featurize(messages)
        if len(embeddings) == 0:
            return self
        if self.model_name == "kmeans" and len(embeddings) >= 2:
            self.model = KMeans(n_clusters=min(3, len(embeddings)), random_state=42)
            self.model.fit(embeddings)
        else:
            self.model = IsolationForest(contamination=0.1, random_state=42)
            self.model.fit(embeddings)
        return self

    def score(self, message: str, history: List[str]) -> float:
        candidate = [message]
        messages = list(history[-100:]) + candidate
        embeddings = self.vectorizer.fit_transform(messages).toarray()
        if self.model_name == "kmeans" and len(embeddings) >= 2:
            self.model = KMeans(n_clusters=min(3, len(embeddings)), random_state=42)
            self.model.fit(embeddings)
            distances = np.linalg.norm(embeddings - self.model.cluster_centers_[self.model.predict(embeddings)], axis=1)
            return float(distances[-1])

        self.model = IsolationForest(contamination=0.1, random_state=42)
        self.model.fit(embeddings)
        scores = self.model.decision_function(embeddings)
        return float(scores[-1])

    def is_anomalous(self, score: float) -> bool:
        return score < self.threshold

    def inspect(self, message: str, score: float) -> Dict[str, Union[str, float]]:
        return {
            "message": message,
            "score": score,
            "threshold": self.threshold,
            "model": self.model_name,
        }
