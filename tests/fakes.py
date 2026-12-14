"""Dublery testowe (test doubles) — udają prawdziwy model, żeby testy nie potrzebowały 500 MB z dysku."""


class FakePredictor:
    """Udaje SentimentPredictor: zawsze zwraca ten sam wynik, nie wczytuje żadnego modelu."""
    version = "fake-v0"

    def predict(self, text: str) -> tuple[str, float]:
        return "Negative", 0.9


class FailingPredictor:
    """Udaje model, który się wywala — do sprawdzenia ścieżki błędu (status `failed`)."""
    version = "fake-broken"

    def predict(self, text: str) -> tuple[str, float]:
        raise RuntimeError("model się zepsuł")
