import os
from pathlib import Path

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.engine import URL

try:
    from dotenv import dotenv_values
except ImportError:
    dotenv_values = None

ROOT = Path(__file__).resolve().parents[1]
db_init = SQLAlchemy()


def database_uri():
    if dotenv_values:
        for key, value in dotenv_values(ROOT / ".env").items():
            if value is not None and (key.startswith(("DB_", "FLASK_")) or key == "DATABASE_URI"):
                os.environ.setdefault(key, value)
    if os.getenv("DATABASE_URI"):
        return os.environ["DATABASE_URI"]
    return URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "ai_tta"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "shixun"),
        query={"charset": "utf8mb4"},
    )
