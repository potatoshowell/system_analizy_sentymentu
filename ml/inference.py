import torch
import os
from transformers import AutoTokenizer, AutoModelForSequenceClassification

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MODEL_PATH = os.path.join(BASE_DIR, "models", "herbert-sentiment-v1")

class SentimentPredictor:
    def __init__(self, model_path: str = DEFAULT_MODEL_PATH):
        self.model_path = model_path
        self.version = "herbert-v1.0"
        
        # 1. Ładowanie tokenizatora i modelu TYLKO RAZ przy tworzeniu obiektu
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_path)
        self.model.eval()  # Wyłączenie Dropoutu dla stabilnej inferencji

    def predict(self, text: str) -> tuple[str, float]:
        """Wykonuje szybką inferencję na załadowanym w pamięci modelu."""
        # 1. Tokenizacja
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=128)

        # 2. Predykcja bez obliczania gradientów
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits

        # 3. Softmax
        probs = torch.softmax(logits, dim=-1)

        # 4. Wyciągnięcie etykiety i pewności
        predicted_id = int(torch.argmax(probs, dim=-1).item())
        confidence = float(probs[0][predicted_id].item())
        label = self.model.config.id2label[predicted_id]

        return label, round(confidence, 4)


# Test bezpośredni w konsoli
if __name__ == "__main__":
    predictor = SentimentPredictor()
    label, confidence = predictor.predict("Świetny produkt, polecam!")
    print(f"Wynik: {label} (pewność: {confidence})")