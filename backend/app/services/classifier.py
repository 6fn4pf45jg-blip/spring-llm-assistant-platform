from pathlib import Path
import time
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

from ..core.config import BERT_MODEL_DIR

MODEL_DIR = Path(BERT_MODEL_DIR)


class TicketClassifier:
    """Inference wrapper for a locally fine-tuned BERT checkpoint."""

    def __init__(self):
        self.available = MODEL_DIR.exists()
        if self.available:
            self.tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
            self.model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR)
            self.model.eval()

    def predict(self, text: str) -> tuple[str, float]:
        result = self.predict_detailed(text)
        return result["priority"], result["confidence"]

    def predict_detailed(self, text: str) -> dict:
        if not self.available:
            raise RuntimeError(
                "BERT checkpoint not found. Train it with: python scripts/train_bert.py"
            )
        started = time.perf_counter()
        inputs = self.tokenizer(
            text, return_tensors="pt", truncation=True, padding=True, max_length=256
        )
        with torch.no_grad():
            logits = self.model(**inputs).logits
            probabilities = torch.softmax(logits, dim=-1)[0]
        index = int(torch.argmax(probabilities))
        values = probabilities.tolist()
        return {
            "priority": "urgent" if index == 1 else "normal",
            "confidence": float(probabilities[index]),
            "probabilities": {"normal": float(values[0]), "urgent": float(values[1])},
            "latency_ms": (time.perf_counter() - started) * 1000,
        }
