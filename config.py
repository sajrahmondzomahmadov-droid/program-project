import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("TASK_MANAGER_DATA", BASE_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)

class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only-change-this-secret")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-change-this-jwt-secret")
    JWT_ACCESS_TOKEN_EXPIRES = 8 * 60 * 60
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{(DATA_DIR / 'tasks.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CREATE_ADMIN = True
