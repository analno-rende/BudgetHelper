import pytest
import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app, db
from models.user_model import User
from models.transaction_model import Transaction


@pytest.fixture
def client():
    """Create a test client with a test database."""
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    app.config["LOGIN_DISABLED"] = False
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            # Create test user if it doesn't exist
            if not User.query.filter_by(username="testuser").first():
                user = User(username="testuser")
                user.set_password("12345")
                db.session.add(user)
                db.session.commit()
        yield client
        with app.app_context():
            db.drop_all()


def login(client):
    """Helper function to login the test user."""
    return client.post("/login", json={"username": "testuser", "password": "12345"})


def test_login(client):
    """Test user login functionality."""
    response = login(client)
    assert response.status_code == 200
    assert "message" in response.json
    assert response.json["message"] == "Login successful"


def test_add_transaction(client):
    """Test adding a new transaction."""
    # Login first
    login_response = login(client)
    assert login_response.status_code == 200

    # Add income transaction
    response = client.post(
        "/transactions",
        json={
            "amount": 100.0,
            "description": "Test payment",
            "type": "income",
            "date": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert response.status_code == 201
    assert response.json["type"] == "income"
    assert response.json["category"] == "income"

    # Add spending transaction
    response = client.post(
        "/transactions",
        json={
            "amount": 50.0,
            "description": "Groceries",
            "type": "spending",
            "date": datetime.now(timezone.utc).isoformat(),
        },
    )
    assert response.status_code == 201
    assert response.json["type"] == "spending"
    assert "category" in response.json


def test_get_transactions(client):
    """Test retrieving transactions."""
    # Login first
    login_response = login(client)
    assert login_response.status_code == 200

    # Add a transaction
    client.post(
        "/transactions",
        json={
            "amount": 50.0,
            "description": "Groceries",
            "type": "spending",
            "date": datetime.now(timezone.utc).isoformat(),
        },
    )

    # Get all transactions
    response = client.get("/transactions")
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert any(tx["description"] == "Groceries" for tx in data)


def test_get_empty_transactions(client):
    """Test getting transactions when none exist."""
    # Login first
    login_response = login(client)
    assert login_response.status_code == 200

    # Get all transactions
    response = client.get("/transactions")
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)
    assert len(data) == 0


def test_prediction_endpoint(client):
    """Test spending predictions endpoint."""
    # Login first
    login_response = login(client)
    assert login_response.status_code == 200

    # Add income transaction
    client.post(
        "/transactions",
        json={
            "amount": 200.0,
            "description": "Salary",
            "type": "income",
            "date": datetime.now(timezone.utc).isoformat(),
        },
    )

    # Add spending transaction
    client.post(
        "/transactions",
        json={
            "amount": 50.0,
            "description": "Groceries",
            "type": "spending",
            "date": datetime.now(timezone.utc).isoformat(),
        },
    )

    # Get predictions
    response = client.get("/predict")
    assert response.status_code == 200
    data = response.get_json()

    # Check all required fields are present
    assert "predicted_spending" in data
    assert "total_income" in data
    assert "spending_by_category" in data
    assert "net_balance" in data

    # Verify the values make sense
    assert data["total_income"] == 200.0
    assert data["predicted_spending"] >= 0
    assert isinstance(data["spending_by_category"], dict)
