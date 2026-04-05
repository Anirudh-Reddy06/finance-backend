VALID_USER = {
    "email": "testuser@example.com",
    "password": "strongpassword123",
    "role": "viewer",
}


def test_register_user(client):
    response = client.post("/users/", json=VALID_USER)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == VALID_USER["email"]


def test_register_duplicate_user(client):
    first = client.post("/users/", json=VALID_USER)
    assert first.status_code == 200

    second = client.post("/users/", json=VALID_USER)
    assert second.status_code == 400


def test_login(client):
    register = client.post("/users/", json=VALID_USER)
    assert register.status_code == 200

    response = client.post(
        "/login",
        data={
            "username": VALID_USER["email"],
            "password": VALID_USER["password"],
        },
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
