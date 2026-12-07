import os
import tensorflow as tf
from transformers import AutoTokenizer, TFAutoModelForSequenceClassification

MODEL_PATH = "./models/herbert-sentiment-v1"

def load_sentiment_model():
    #Funkcja ładująca model i tokenizer z lokalnego folderu.
    
    print("⏳ Ładowanie modelu i tokenizera z dysku...")

    # Ładowanie tokenizera
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = TFAutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
    return tokenizer, model

def predict_sentiment(text: str, tokenizer, model):
    #Funkcja analizująca tekst i zwracająca sentyment oraz prawdopodobieństwa.
    
    inputs = tokenizer(text, return_tensors='tf', )
