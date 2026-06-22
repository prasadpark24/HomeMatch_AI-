"""
ml/chatbot_engine.py — Intent classification via TF-IDF similarity.

Interview explanation:
  "Instead of keyword matching, we use TF-IDF (Term Frequency-Inverse Document
  Frequency) to convert text into numeric vectors, then measure cosine similarity
  between the user's message and every example phrase in our intents dataset.
  The intent with the highest-scoring example phrase is selected, but only if the
  score exceeds a confidence threshold — below that threshold, we fall back to a
  helpful message rather than guessing wrong. This is a classic lightweight NLP
  technique: faster and more explainable than an LLM, and it generalises beyond
  exact keyword matches."

No training step needed — TF-IDF is fit once at startup on the example phrases,
then used for similarity lookups at runtime.
"""

import json
import os
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

logger = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
CONFIDENCE_THRESHOLD = 0.45   # below this → fallback (not a confident match)
INTENTS_PATH = os.path.join(os.path.dirname(__file__), "chatbot_intents.json")

FALLBACK_REPLY = (
    "I'm not sure about that one yet. 🤔\n\n"
    "I can help with:\n"
    "• Affordability — 'can I afford this?'\n"
    "• Loan eligibility — 'how much loan can I get?'\n"
    "• EMI calculation — 'what will my EMI be?'\n"
    "• Price prediction — 'is this price fair?'\n"
    "• Rental income — 'will rent cover my EMI?'\n"
    "• Recommendations — 'suggest similar properties'\n\n"
    "Try rephrasing or browse our listings directly!"
)


class IntentClassifier:
    """
    Fits a TF-IDF vectorizer on all example phrases from chatbot_intents.json.
    On each query, computes cosine similarity and returns the best matching intent
    along with its confidence score.

    Why TF-IDF over keyword matching:
    - Handles paraphrasing ("how much can I borrow" matches "loan eligibility")
    - Penalises very common words (the, is, a) via IDF weighting
    - No training loop, no GPU, deterministic and explainable
    """

    def __init__(self):
        with open(INTENTS_PATH, "r") as f:
            intents_data = json.load(f)

        # Flatten: [(phrase, intent_label), ...]
        self.phrases = []
        self.labels  = []
        for intent, examples in intents_data.items():
            for phrase in examples:
                self.phrases.append(phrase.lower())
                self.labels.append(intent)

        # Fit vectorizer on all example phrases
        # ngram_range=(1,2) catches both single words and two-word combos
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        self.phrase_matrix = self.vectorizer.fit_transform(self.phrases)

        logger.info(
            f"[ChatbotEngine] Loaded {len(self.phrases)} phrases "
            f"across {len(intents_data)} intents."
        )

    def classify(self, user_message: str) -> tuple[str, float]:
        """
        Returns (intent_label, confidence_score).
        If score < CONFIDENCE_THRESHOLD, returns ("fallback", score).
        """
        query_vec = self.vectorizer.transform([user_message.lower().strip()])
        similarities = cosine_similarity(query_vec, self.phrase_matrix).flatten()

        best_idx   = int(np.argmax(similarities))
        best_score = float(similarities[best_idx])
        best_intent = self.labels[best_idx]

        logger.debug(
            f"[ChatbotEngine] query='{user_message}' → "
            f"intent='{best_intent}' score={best_score:.3f}"
        )

        if best_score < CONFIDENCE_THRESHOLD:
            return "fallback", best_score

        return best_intent, best_score


# Module-level singleton — loaded once when FastAPI starts, reused on every request
_classifier: IntentClassifier | None = None


def get_classifier() -> IntentClassifier:
    global _classifier
    if _classifier is None:
        _classifier = IntentClassifier()
    return _classifier
