from datetime import datetime
from sqlalchemy import String, Text, Float, Boolean, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.session import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relacje - jeden produkt może mieć wiele recenzji
    raw_reviews = relationship("RawReview", back_populates="product", cascade="all, delete-orphan")
    staging_reviews = relationship("StagingReview", back_populates="product", cascade="all, delete-orphan")


class StagingReview(Base):
    """Tabela-bufor na dane testowe dla symulatora strumienia."""
    __tablename__ = "staging_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True) # Oryginalna ocena 1-5 z Allegro
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id"), nullable=False)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False) # Czy symulator już ją pobrał?

    product = relationship("Product", back_populates="staging_reviews")


class RawReview(Base):
    """Recenzje przyjęte do analizy przez nasze API."""
    __tablename__ = "raw_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey("products.id"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    # ocena 1-5 od klienta, NULL = sklep nie zbiera ocen
    original_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False) # np. user_input, web_scraper, simulator
    # numer opinii w systemie sklepu; NULL = źródło go nie podaje (symulator, POST /reviews)
    external_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True) # pending, processing, done, failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True) # opis błędu, tylko gdy status = failed

    product = relationship("Product", back_populates="raw_reviews")
    prediction = relationship("SentimentPrediction", back_populates="review", 
                              uselist=False, cascade="all, delete-orphan")
    __table_args__ = (
        UniqueConstraint('source', 'external_id', name='uq_raw_reviews_source_external_id'),
    )


class SentimentPrediction(Base):
    """Wynik analizy sentymentu dokonanej przez model HerBERT."""
    __tablename__ = "sentiment_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    review_id: Mapped[int] = mapped_column(Integer, ForeignKey("raw_reviews.id"), nullable=False, unique=True)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False) # herbert-v1.0
    
    label: Mapped[str] = mapped_column(String(20), nullable=False) # 'positive', 'neutral', 'negative'
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False) # np. 0.95 (95% pewności)
    execution_time_ms: Mapped[float] = mapped_column(Float, nullable=False) # czas wnioskowania w ms
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    review = relationship("RawReview", back_populates="prediction")