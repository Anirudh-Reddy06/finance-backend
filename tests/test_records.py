VALID_INCOME_RECORD = {
    "amount": 100.50,
    "type": "income",
    "category": "salary",
    "date": "2025-01-15",
    "description": "Monthly pay",
}


def test_create_record(authorized_client):
    response = authorized_client.post("/records/", json=VALID_INCOME_RECORD)
    assert response.status_code == 200


def test_create_record_validation_error(authorized_client):
    invalid_body = {**VALID_INCOME_RECORD, "amount": -50}
    response = authorized_client.post("/records/", json=invalid_body)
    assert response.status_code == 422


def test_get_records(authorized_client):
    response = authorized_client.get("/records/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_update_record(authorized_client):
    # Setup: Create a record
    create_response = authorized_client.post("/records/", json=VALID_INCOME_RECORD)
    record_id = create_response.json()["id"]

    # Execution: Try to update the amount and description 
    update_data = {"amount": 250.75, "description": "Updated pay"}
    update_response = authorized_client.put(f"/records/{record_id}", json=update_data)
    
    # Verification
    assert update_response.status_code == 200
    assert update_response.json()["amount"] == 250.75
    assert update_response.json()["description"] == "Updated pay"


def test_delete_record(authorized_client):
    # Setup: Create a record
    create_response = authorized_client.post("/records/", json=VALID_INCOME_RECORD)
    record_id = create_response.json()["id"]

    # Execution: Delete the created record (will be soft-deleted)
    delete_response = authorized_client.delete(f"/records/{record_id}")
    assert delete_response.status_code == 204
    
    # Verification: Ensure it no longer appears in the list 
    list_response = authorized_client.get("/records/")
    assert all(record["id"] != record_id for record in list_response.json())
