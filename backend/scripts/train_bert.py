"""Fine-tune multilingual BERT. Input CSV: data/tickets.csv (text,label), normal=0, urgent=1."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

import numpy as np
import pandas as pd
from datasets import Dataset
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, classification_report
from transformers import (
    AutoTokenizer, AutoModelForSequenceClassification,
    TrainingArguments, Trainer,
)

MODEL_NAME = "bert-base-multilingual-cased"
OUTPUT_DIR = str(BASE_DIR / "outputs" / "bert-ticket-classifier")

def main():
    data = pd.read_csv(BASE_DIR / "data" / "tickets.csv").dropna(subset=["text", "label"])
    train_df, test_df = train_test_split(
        data, test_size=0.2, random_state=42, stratify=data["label"]
    )
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    def tokenize(batch):
        return tokenizer(
            batch["text"], truncation=True, padding="max_length", max_length=256
        )

    train_ds = Dataset.from_pandas(train_df[["text", "label"]].reset_index(drop=True))
    test_ds = Dataset.from_pandas(test_df[["text", "label"]].reset_index(drop=True))
    train_ds = train_ds.map(tokenize, batched=True)
    test_ds = test_ds.map(tokenize, batched=True)
    train_ds = train_ds.rename_column("label", "labels")
    test_ds = test_ds.rename_column("label", "labels")
    columns = ["input_ids", "attention_mask", "labels"]
    train_ds.set_format(type="torch", columns=columns)
    test_ds.set_format(type="torch", columns=columns)

    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2)

    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        predictions = np.argmax(logits, axis=-1)
        return {"f1_urgent": f1_score(labels, predictions, pos_label=1)}

    args = TrainingArguments(
        output_dir=str(BASE_DIR / "outputs" / "training"),
        eval_strategy="epoch",
        save_strategy="epoch",
        learning_rate=2e-5,
        per_device_train_batch_size=4,
        per_device_eval_batch_size=4,
        num_train_epochs=3,
        weight_decay=0.01,
        load_best_model_at_end=True,
        metric_for_best_model="f1_urgent",
        report_to="none",
    )
    trainer = Trainer(
        model=model, args=args, train_dataset=train_ds,
        eval_dataset=test_ds, compute_metrics=compute_metrics
    )
    trainer.train()
    print("Evaluation:", trainer.evaluate())
    prediction = trainer.predict(test_ds)
    y_pred = np.argmax(prediction.predictions, axis=-1)
    print(classification_report(
        prediction.label_ids, y_pred, target_names=["normal", "urgent"]
    ))
    trainer.save_model(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)

if __name__ == "__main__":
    main()
