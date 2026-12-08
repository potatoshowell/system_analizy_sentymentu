from alembic import command
from alembic.config import Config

from config import PROJECT_ROOT


def init_db():
    print("Uruchamianie migracji bazy danych...")
    alembic_cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    command.upgrade(alembic_cfg, "head")
    print("Schemat bazy jest aktualny.")

if __name__ == "__main__":
    init_db()