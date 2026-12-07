import os
import tensorflow as tf
from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    TFAutoModelForSequenceClassification,
)

# 1. Konfiguracja
MODEL_NAME = "allegro/herbert-base-cased"
OUTPUT_DIR = "./models/herbert-sentiment-v1"
MAX_LENGTH = 128
BATCH_SIZE = 16
EPOCHS = 2

def map_rating_to_sentiment(example):
    """
    Mapowanie gwiazdek Allegro (1.0 - 5.0) na 3 klasy sentymentu:
    1.0, 2.0 -> 0 (Negative)
    3.0      -> 1 (Neutral)
    4.0, 5.0 -> 2 (Positive)
    """
    rating = example["rating"]
    if rating in [1.0, 2.0]:
        label = 0
    elif rating == 3.0:
        label = 1
    else:  # 4.0, 5.0
        label = 2
    return {"label": label}

def main():
    print("🚀 Ładowanie datasetu Allegro Reviews z Hugging Face...")
    # Pobieramy próbkę danych do szybkiego treningu
    dataset = load_dataset("allegro/allegro_reviews", split={"train": "train[:5000]", "test": "test[:1000]"})

    print("🔄 Mapowanie etykiet na 3 klasy (0: Neg, 1: Neu, 2: Pos)...")
    dataset = dataset.map(map_rating_to_sentiment)

    print("🔤 Ładowanie tokenizera HerBERT...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    print("⚡ Tokenizacja tekstu...")
    def tokenize_function(examples):
        return tokenizer(
            examples["text"],
            truncation=True,
            padding="max_length",
            max_length=MAX_LENGTH
        )

    tokenized_dataset = dataset.map(tokenize_function, batched=True)

    print("🔄 Konwersja zbioru danych do formatu TensorFlow Dataset...")
    # Konwertujemy zbiór z HuggingFace do native TF Dataset
    tf_train_dataset = tokenized_dataset["train"].to_tf_dataset(
        columns=["input_ids", "token_type_ids", "attention_mask"],
        label_cols=["label"],
        shuffle=True,
        batch_size=BATCH_SIZE
    )

    tf_test_dataset = tokenized_dataset["test"].to_tf_dataset(
        columns=["input_ids", "token_type_ids", "attention_mask"],
        label_cols=["label"],
        shuffle=False,
        batch_size=BATCH_SIZE
    )

    print("🤖 Ładowanie modelu HerBERT dla TensorFlow (Keras)...")
    model = TFAutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=3,
        id2label={0: "Negative", 1: "Neutral", 2: "Positive"},
        label2id={"Negative": 0, "Neutral": 1, "Positive": 2},
        from_pt=True
    )   

    # Optymalizator z wolniejszym uczeniem (Standard dla BERT-a)
    optimizer = tf.keras.optimizers.Adam(learning_rate=2e-5)
    loss = tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True)
    metrics = [tf.keras.metrics.SparseCategoricalAccuracy("accuracy")]

    model.compile(optimizer=optimizer, loss=loss, metrics=metrics)

    print("🔥 Rozpoczynanie treningu (Keras fit)...")
    model.fit(
        tf_train_dataset,
        validation_data=tf_test_dataset,
        epochs=EPOCHS
    )

    print(f"💾 Zapisywanie modelu i tokenizera w folderze {OUTPUT_DIR}...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print("✅ Trening w TensorFlow zakończony sukcesem!")

if __name__ == "__main__":
    main()