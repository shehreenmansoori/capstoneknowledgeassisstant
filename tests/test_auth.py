import pytest
from fastapi.testclient import TestClient
from core.auth import app

@pytest.fixture
def client():
    return TestClient(app)

# def test_user_with_valid_data(client):
#     response = client.post(
#         "/register",
#         json={
#             "username": "newuser",
#             "email": "newuser999@gmail.com",
#             "password": "newuser123"
#         }
#     )
#     assert response.status_code == 200

def test_user_with_invalid_data(client):
    response = client.post(
        "/register",
        json = {
            "username":1234,
            "email": 12345,
            "password":12345
        }
    )
    assert response.status_code == 422

def test_user_with_empty_data(client):
    response = client.post(
        "/register",
        json = {
            "username":"",
            "email":"123@gmail.com",
            "password":"123"
        }
    )
    assert response.status_code == 422

