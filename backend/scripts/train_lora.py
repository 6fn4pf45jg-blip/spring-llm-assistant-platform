"""Minimal LoRA/PEFT training example for a small causal LM."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer
from peft import LoraConfig, get_peft_model, TaskType
import torch

MODEL_NAME = "Qwen/Qwen2.5-0.5B"

def main():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME, torch_dtype=torch.float32
    )
    config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        target_modules=["q_proj", "v_proj"],
    )
    model = get_peft_model(model, config)
    model.print_trainable_parameters()

    dataset = load_dataset("Abirate/english_quotes", split="train[:300]")

    def preprocess(batch):
        texts = ["Quote: " + quote for quote in batch["quote"]]
        encoded = tokenizer(
            texts, truncation=True, max_length=128, padding="max_length"
        )
        encoded["labels"] = [ids[:] for ids in encoded["input_ids"]]
        return encoded

    tokenized = dataset.map(
        preprocess, batched=True, remove_columns=dataset.column_names
    )
    args = TrainingArguments(
        output_dir=str(BASE_DIR / "outputs" / "lora-training"),
        per_device_train_batch_size=1,
        num_train_epochs=1,
        learning_rate=2e-4,
        logging_steps=10,
        save_strategy="epoch",
        report_to="none",
    )
    trainer = Trainer(model=model, args=args, train_dataset=tokenized)
    trainer.train()
    model.save_pretrained(str(BASE_DIR / "outputs" / "lora-adapter"))
    tokenizer.save_pretrained(str(BASE_DIR / "outputs" / "lora-adapter"))

if __name__ == "__main__":
    main()
