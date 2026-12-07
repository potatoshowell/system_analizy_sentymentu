import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from config import settings


@st.cache_resource
def get_engine() -> Engine:
    """Jedna pula połączeń z bazą współdzielona przez wszystkie strony dashboardu."""
    return create_engine(settings.database_url, pool_pre_ping=True)
