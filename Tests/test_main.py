from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_add_car():
    # Create new car
    response = client.post("/cars", json={
        "model": "Toyota Corolla",
        "year": 2020
    })

    print(response.json())
    assert response.status_code == 200
    data = response.json()

    assert data["model"] == "Toyota Corolla"
    assert data["year"] == 2020
    assert data["status"] == "available"
    assert "id" in data


def test_get_cars():
    # Create 3 cars 
    client.post("/cars", json={"model": "Mazda 3", "year": 2021})
    client.post("/cars", json={"model": "Honda Civic", "year": 2022})
    client.post("/cars", json={"model": "Toyota Yaris", "year": 2023})

    response = client.get("/cars")
    assert response.status_code == 200
    cars = response.json()

    # We're supposed to get a list at least a size of 3
    assert isinstance(cars, list)
    assert len(cars) >= 3

def test_update_car():
    # Create new car
    create_response = client.post("/cars", json={
        "model": "Kia Rio",
        "year": 2020
    })

    assert create_response.status_code == 200
    car = create_response.json()
    car_id = car["id"]

    # Update car year and model: 2020 -> 2021, Kia Rio -> Kia Rio X
    response = client.put(f"/cars/{car_id}", json={
        "model": "Kia Rio X",
        "year": 2021
    })

    assert response.status_code == 200
    updated_car = response.json()

    assert updated_car["id"] == car_id
    assert updated_car["model"] == "Kia Rio X"
    assert updated_car["year"] == 2021

def test_rent_car():
    # Create new car
    car_response = client.post("/cars", json={
        "model": "Hyundai i30",
        "year": 2022
    })

    assert car_response.status_code == 200
    car_id = car_response.json()["id"]

    # Rent created car
    response = client.post("/rentals", json={
        "car_id": car_id,
        "customer_name": "Or Bar",
        "start_date": "2026-03-14",
        "end_date": "2026-03-18"
    })

    assert response.status_code == 200
    rental = response.json()

    assert rental["car_id"] == car_id
    assert rental["customer_name"] == "Or Bar"
    assert "id" in rental

def test_end_rental():
    # Create new car
    car_response = client.post("/cars", json={
        "model": "Subaru Impreza",
        "year": 2021
    })

    assert car_response.status_code == 200
    car_id = car_response.json()["id"]

    # Rent created car
    rental_response = client.post("/rentals", json={
        "car_id": car_id,
        "customer_name": "Yair Bar",
        "start_date": "2026-03-14",
        "end_date": "2026-03-18"
    })

    assert rental_response.status_code == 200
    rental_id = rental_response.json()["id"]

    # End rental 
    response = client.post(f"/rentals/{rental_id}/end")
    assert response.status_code == 200

    data = response.json()
    assert data["rental_id"] == rental_id
    assert data["car"]["status"] == "available"
    
def test_metrics():
    # get metrics - we already have from the previous tests
    response = client.get("/metrics")
    assert response.status_code == 200
    metrics_text = response.text

    # We can't really compare the the metrics to a real value so we make sure at least we get them all
    assert "available_cars" in metrics_text
    assert "ongoing_rentals" in metrics_text
    assert "average_request_duration_seconds" in metrics_text
    assert "request_duration_seconds" in metrics_text
