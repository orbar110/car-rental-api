# Car Rental API
This project implements a simple REST API for managing a car rental system.
The API allows managing cars, creating and ending rentals, and exposes monitoring metrics for the system.  
The project is built using **FastAPI**, **SQLAlchemy**, and **SQLite**, and includes **logging**, **Prometheus metrics**, **unit tests**, and **Docker support**. 

# Features
- Create a new car
- Update car details
- Retrieve all cars
- Filter cars by status
- Rent a car
- End an active rental

# Monitoring
The system exposes Prometheus metrics such as:
- Available cars
- Ongoing rentals
- Request duration histogram
- Average request duration

# Endpoints
- POST /cars (Create a new car)
- PUT /cars/{car_id} {update specific car}
- GET /cars (list all cars)
- GET /cars/{status} (list all cars by specific status)
- POST /rentals (rental a car)
- POST /rentals/{rental_id}/end (end rental of a car)
- GET /metrices (Get all collected metrices)

# Database
The project uses SQLite as the database together with SQLAlchemy ORM.
SQLAlchemy ORM is used to define the data models dynamiclly and also allows us to define relationships between the tables (for example between cars and rentals), which helps us organize the database in a structured way and retrieve information more efficeiently.

# Running the Server
- Install dependencies: pip install -r requirements.txt
- Run the API server: python -m uvicorn main:app --reload
- The API will be available at: http://localhost:8000
- Interactive API documentation (Swagger): http://localhost:8000/docs

# Tests
Tests are implemented using pytest.
Tests can be runable with pytest from the main directory root, for example: python -m pytest
The tests cover:
- Creating a car
- Retrieving cars
- Updating Cars
- Renting a car
- Ending a rental
- Metrices endpoint

# Running with docker
- Build the Docker image: docker build -t car-rental-api .
- Run the container: docker run -p 8000:8000 car-rental-api
- The API will be available at: http://localhost:8000
- Interactive API documentation (Swagger): http://localhost:8000/docs

