import os

from dotenv import load_dotenv

load_dotenv()


def get_environment() -> str:
    return os.getenv("APP_ENVIRONMENT", "development").strip().lower()


def is_production() -> bool:
    return get_environment() in {"production", "prod"}
