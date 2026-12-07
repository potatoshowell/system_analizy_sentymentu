import os
import torch
import numpy as np
from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments,
    DataCollatorWithPadding
)
from sklearn.metrics import accuracy_score, precision_recall_fscore_support

from config import PROJECT_ROOT, settings

# 1. Konfiguracja
MODEL_NAME = "allegro/herbert-base-cased"
OUTPUT_DIR = settings.model_path
CHECKPOINTS_DIR = PROJECT_ROOT / "models" / "checkpoints"
MAX_LENGTH = 128
BATCH_SIZE = 16
EPOCHS = 2

def map_rating_to_sentiment(example):
    # Konwertujemy rating (który może być liczbą lub floatem/stringiem)
    rating = float(example["rating"])
    if rating in [1.0, 2.0]:
        label = 0
    elif rating == 3.0:
        label = 1
    else:  # 4.0, 5.0
        label = 2
    return {"label": label}

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)
    precision, recall, f1, _ = precision_recall_fscore_support(labels, predictions, average='weighted')
    acc = accuracy_score(labels, predictions)
    return {
        'accuracy': acc,
        'f1': f1,
        'precision': precision,
        'recall': recall
    }

def main():
    print("🚀 Ładowanie datasetu Allegro Reviews (KLEJ) z Hugging Face...")
    # Poprawna nazwa datasetu na HuggingFace Hub:
    dataset = load_dataset('allegro/klej-allegro-reviews', split={'train': "train[:5000]", "test": "test[:1000]"})
    
    print("🔄 Mapowanie etykiet na 3 klasy...")
    dataset = dataset.map(map_rating_to_sentiment)
    
    print("🔤 Ładowanie tokenizera HerBERT...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    print("⚡ Tokenizacja tekstu...")
    def tokenize_function(examples):
        return tokenizer(examples['text'], truncation=True, max_length=MAX_LENGTH)

    tokenized_dataset = dataset.map(tokenize_function, batched=True)

    print("🤖 Ładowanie modelu HerBERT dla PyTorch...")
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=3,
        id2label={0: "Negative", 1: "Neutral", 2: "Positive"},
        label2id={"Negative": 0, "Neutral": 1, "Positive": 2}
    )

    training_args = TrainingArguments(
        output_dir=str(CHECKPOINTS_DIR),
        eval_strategy='epoch',
        save_strategy='epoch',
        learning_rate=2e-5,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        num_train_epochs=EPOCHS,
        weight_decay=0.01,
        logging_steps=50,
        load_best_model_at_end=True,
        metric_for_best_model='f1',
        report_to='none'
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset['train'],
        eval_dataset=tokenized_dataset['test'],
        processing_class=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
        compute_metrics=compute_metrics,        
    )

    print("🔥 Rozpoczynanie treningu...")
    trainer.train()

    print(f"💾 Zapisywanie modelu i tokenizera w folderze {OUTPUT_DIR}...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print("✅ Trening w PyTorch zakończony sukcesem!")

if __name__ == "__main__":
    main()