import pytest
from app import app as flask_app
from extensions import db
import os


@pytest.fixture
def app():
    """Create and configure a Flask app for testing."""
    # Use a test database
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False

    # Create the database and load test data
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """A test CLI runner for the app."""
    return app.test_cli_runner()


@pytest.fixture
def auth_client(client):
    """A test client with an authenticated user."""
    # Register a test user
    client.post("/register", json={"username": "testuser", "password": "testpass"})

    # Login the test user
    client.post("/login", json={"username": "testuser", "password": "testpass"})

    return client
