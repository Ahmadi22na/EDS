"""
Configuration module for EDS.
"""

import os

MAX_CONTENT_SIZE = 16  # in MB

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "fallback-dev-key")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    OUTPUT_FOLDER = os.path.join(BASE_DIR, "outputs")
    MAX_CONTENT_LENGTH = MAX_CONTENT_SIZE * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {"xlsx", "xls", "csv"}

    # OR-Tools solver time limit (seconds)
    SOLVER_TIME_LIMIT_MACRO = int(os.getenv("SOLVER_TIME_LIMIT_MACRO"))
    SOLVER_TIME_LIMIT_MICRO = int(os.getenv("SOLVER_TIME_LIMIT_MICRO"))


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
