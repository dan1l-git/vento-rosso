import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest

from app import app as flask_app
from database import db


@pytest.fixture
def app():
    # Configure Flask for testing with an in-memory temporary database
    flask_app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False
    })

    # Create an application context
    with flask_app.app_context():
        # Create all tables in the empty test database
        db.create_all()
        yield flask_app
        # Drop the database after the test execution
        db.session.remove()
        db.drop_all()