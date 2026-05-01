from flask_sqlalchemy import SQLAlchemy
from contextlib import contextmanager

# Global DB instance
db = SQLAlchemy()


@contextmanager
def get_session():
    """
    Provide a transactional scope around a series of operations.
    Works with Flask-SQLAlchemy.
    """
    session = db.session
    try:
        yield session
    finally:
        session.close()
