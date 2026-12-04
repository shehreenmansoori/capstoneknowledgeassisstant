import pytest
from fastapi.testclient import TestClient
from core.main import app
from core.auth import get_current_user

@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: None
    return TestClient(app)

def test_ask_question_valid(client):
    response = client.post(
        "/ask",
        json={
            "query": "What is RAG?",
            "session_id": "12345",
            "enable_web_search": False
        }
    )
    assert response.status_code == 200

def test_ask_question_missing_query(client):
    response = client.post(
        "/ask",
        json={
            "session_id": "12345",
            "enable_web_search": False
        }
    )
    assert response.status_code == 422

def test_ask_question_empty_query(client):
    response = client.post(
        "/ask",
        json={
            "query": "",
            "session_id": "12345"
        }
    )
    assert response.status_code == 422

def test_ask_question_missing_session_id(client):
    response = client.post(
        "/ask",
        json={
            "query": "What is RAG?"
        }
    )
    assert response.status_code == 422

def test_ask_question_empty_session_id(client):
    response = client.post(
        "/ask",
        json={
            "query": "What is RAG?",
            "session_id": ""
        }
    )
    assert response.status_code == 422

def test_ask_question_invalid_web_search(client):
    response = client.post(
        "/ask",
        json={
            "query": "What is RAG?",
            "session_id": "12345",
            "enable_web_search": "abcd"
        }
    )
    assert response.status_code == 422