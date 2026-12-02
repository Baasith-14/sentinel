from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session

from app.models.db_models import DatasetRecord
from app.schemas.assessment import MLSignalOut


@dataclass
class ModelMetadata:
    version: str
    trained_on_records: int
    origins_used: List[str]
    train_size: int
    test_size: int
    test_accuracy: Optional[float]
    test_macro_f1: Optional[float]
    limitations: str


class ModularNLPClassifier:
    """
    Transparent, modular TF-IDF + LogisticRegression advisory text classifier.
    Strictly trained ONLY on labeled knowledge-base records (clearly marked as synthetic/reference).
    Designed as a replaceable plugin layer alongside contextual evidence detection.
    """

    MODEL_VERSION = "tfidf-logreg-v1.0-synthetic-advisory"

    def __init__(self) -> None:
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.clf: Optional[LogisticRegression] = None
        self.metadata: Optional[ModelMetadata] = None

    def train_from_records(self, records: List[DatasetRecord]) -> Optional[ModelMetadata]:
        usable = [
            r for r in records
            if r.content_text and len(r.content_text.strip()) >= 15 and r.label in {
                "LEGITIMATE", "SUSPICIOUS", "CONTRADICTORY", "IMPERSONATED"
            }
        ]
        if len(usable) < 8:
            self.vectorizer = None
            self.clf = None
            self.metadata = None
            return None

        texts = [r.content_text for r in usable]
        # Binary advisory target: 1 = Risk-bearing (SUSPICIOUS / CONTRADICTORY / IMPERSONATED), 0 = LEGITIMATE
        labels = [0 if r.label == "LEGITIMATE" else 1 for r in usable]
        if len(set(labels)) < 2:
            return None

        origins = sorted({r.data_origin for r in usable})
        stratify_arg = labels if min(labels.count(0), labels.count(1)) >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.25, random_state=42, stratify=stratify_arg
        )

        vec = TfidfVectorizer(ngram_range=(1, 2), max_features=1500, stop_words="english")
        X_train_mat = vec.fit_transform(X_train)
        clf = LogisticRegression(max_iter=500, class_weight="balanced", random_state=42)
        clf.fit(X_train_mat, y_train)

        test_acc: Optional[float] = None
        test_f1: Optional[float] = None
        if len(X_test) >= 2 and len(set(y_test)) >= 1:
            preds = clf.predict(vec.transform(X_test))
            test_acc = round(float(accuracy_score(y_test, preds)), 3)
            test_f1 = round(float(f1_score(y_test, preds, average="macro", zero_division=0)), 3)

        self.vectorizer = vec
        self.clf = clf
        self.metadata = ModelMetadata(
            version=self.MODEL_VERSION,
            trained_on_records=len(usable),
            origins_used=origins,
            train_size=len(X_train),
            test_size=len(X_test),
            test_accuracy=test_acc,
            test_macro_f1=test_f1,
            limitations=(
                "Trained on a small synthetic and reference seed corpus for prototype demonstration. "
                "Advisory text score is NOT calibrated against real-world fraud prevalence."
            ),
        )
        return self.metadata

    def ensure_trained(self, db: Optional[Session]) -> None:
        if self.clf is not None and self.vectorizer is not None:
            return
        if db is None:
            return
        records = db.query(DatasetRecord).all()
        self.train_from_records(records)

    def predict(self, text: str, db: Optional[Session] = None) -> MLSignalOut:
        self.ensure_trained(db)
        if not text or len(text.strip()) < 20 or self.clf is None or self.vectorizer is None or self.metadata is None:
            return MLSignalOut(
                model_available=False,
                model_version=self.MODEL_VERSION,
                advisory_label=None,
                advisory_score=None,
                top_contributing_terms=[],
                training_origin_notice="Trained on clearly labeled SYNTHETIC_DATA / EXTERNAL_REFERENCE_DATA only.",
                limitation_note=(
                    "ML advisory signal skipped (insufficient input text or model corpus not yet initialized)."
                ),
            )

        vec_x = self.vectorizer.transform([text])
        prob_risk = float(self.clf.predict_proba(vec_x)[0][1])

        feature_names = np.array(self.vectorizer.get_feature_names_out())
        coefs = self.clf.coef_[0]
        row_arr = vec_x.toarray()[0]
        contributions = row_arr * coefs
        nonzero_idx = np.where(row_arr > 0)[0]
        top_terms: List[str] = []
        if len(nonzero_idx) > 0:
            ranked = sorted(nonzero_idx, key=lambda idx: abs(contributions[idx]), reverse=True)[:5]
            for idx in ranked:
                direction = "+" if contributions[idx] > 0 else "-"
                top_terms.append(f"{feature_names[idx]} ({direction})")

        if prob_risk >= 0.65:
            adv_label = "ELEVATED_TEXT_RISK_SIGNAL"
        elif prob_risk <= 0.35:
            adv_label = "LOW_TEXT_RISK_SIGNAL"
        else:
            adv_label = "AMBIGUOUS_TEXT_SIGNAL"

        return MLSignalOut(
            model_available=True,
            model_version=self.metadata.version,
            advisory_label=adv_label,
            advisory_score=round(prob_risk, 3),
            top_contributing_terms=top_terms,
            training_origin_notice=(
                f"Trained on {self.metadata.trained_on_records} labeled records "
                f"({', '.join(self.metadata.origins_used)}). Holdout accuracy={self.metadata.test_accuracy}."
            ),
            limitation_note=self.metadata.limitations,
        )


ml_classifier = ModularNLPClassifier()
