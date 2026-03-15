from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from prometheus_client import Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST
from Components.database import session_local, base, engine
from Components.car import Car
from Components.rental import Rental
from datetime import date
import time
import logging

# Define logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("app.log"),
        logging.StreamHandler()
    ]
)

# Create logger file
logger = logging.getLogger(__name__)

# metrics
available_cars_gauge = Gauge( # Available cars counter
    "available_cars",
    "Number of available cars"
)

ongoing_rentals_gauge = Gauge( # Rented cars counter
    "ongoing_rentals",
    "Number of ongoing rentals"
)

request_duration_histogram = Histogram( # Histogram of all requests
    "request_duration_seconds",
    "Request duration in seconds",
    ["method", "endpoint"]
)

requests_status = {}

average_request_duration = Gauge( # Average of all requests
    "average_request_duration_seconds",
    "Average request duration in seconds",
    ["method", "endpoint"]
)

# Update metrics from current database state
def update_metrics():
    db = session_local()
    available_cars = db.query(Car).filter(Car.status == "available").count()
    ongoing_rentals = db.query(Car).filter(Car.status == "rented").count()

    available_cars_gauge.set(available_cars)
    ongoing_rentals_gauge.set(ongoing_rentals)
    db.close()

# Create database (if not exists)
base.metadata.create_all(bind=engine)
logger.info("Connected to database sucessfully")

# Initiallize metrics
update_metrics()

# Define request schemas - allow FastAPI to recognize parameters on requests
class CarCreate(BaseModel):
    model: str
    year: int

class CarUpdate(BaseModel):
    model: str | None = None 
    year: int | None = None

class RentalCreate(BaseModel):
    car_id: int
    customer_name: str 
    start_date: date 
    end_date: date

# Create api object
app = FastAPI()

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        f"Unhandled exception: {exc} | path={request.url.path}"
    )

    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error"}
    )


# Middleware to calculate histogram and average response time
@app.middleware("http")
async def track_request_duration(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request) # Stop middleware and continue to endpoint, return back here when finished
    duration = time.time() - start_time

    method = request.method
    route = request.scope.get("route")
    endpoint = route.path if route else request.url.path # Don't split same route within diffrent parameters
    
    # Skip unecessary endpoints
    if endpoint == "/metrics" or endpoint == "/docs" or endpoint == "/openapi.json":
        return response 
    
    # Histogram metric
    request_duration_histogram.labels(
        method=method,
        endpoint=endpoint
    ).observe(duration)

    key = (method, endpoint)

    # Initiallize key 
    if key not in requests_status:
        requests_status[key] = {"sum": 0, "count": 0}

    requests_status[key]["sum"] += duration
    requests_status[key]["count"] += 1

    avg = requests_status[key]["sum"] / requests_status[key]["count"]
    average_request_duration.labels(
        method=method,
        endpoint=endpoint
    ).set(avg)

    return response

# Status
@app.get("/")
def status():
    return {"status": "Active"}

# Add a new car
@app.post("/cars")
async def add_car(car: CarCreate):
    logger.info(f"POST request - car create data: {car.model_dump()}")

    new_car = Car(model=car.model, year=car.year) # Status is default available
    db = session_local() # Open connection
    db.add(new_car)
    db.commit() # Updates the database
    db.refresh(new_car) # Updates the internal memory (python objects)

    result = new_car.get_json()
    update_metrics()
    logger.info(f"POST request - Car created successfully: id={new_car.id}, model={new_car.model}")
    
    db.close()
    return result

# Update car details
@app.put("/cars/{car_id}")
async def update_car(car_id: int, car_data: CarUpdate):
    logger.info(f"PUT request - update car id {car_id}, data: {car_data.model_dump()}")
    db = session_local()
    car = db.get(Car, car_id)

    if car is None:
        logger.warning(f"PUT request - update failed: car id {car_id} not found")
        db.close()
        return {"error": f"Car id {car_id} doesn't exists"}

    if car_data.model is not None:
        car.model = car_data.model

    if car_data.year is not None:
        car.year = car_data.year

    db.commit()
    result = car.get_json()
    logger.info(
        f"PUT request - Car updated: id={car.id}, model={car.model}, year={car.year}, status={car.status}"
    )

    db.close()
    update_metrics()
    return result

# Get all cars
@app.get("/cars")
def get_cars(status: str = None):
    logger.info(f"GET request - get all cars with status: {status}")
    db = session_local()
    
    if status:
        cars = db.query(Car).filter(Car.status == status).all()

    else:
        cars = db.query(Car).all()

    result = [car.get_json() for car in cars]
    logger.info(f"GET request - Found {len(result)} cars")

    db.close()
    return result

# Rental new car
@app.post("/rentals")
async def rental_car(rental: RentalCreate):
    logger.info(f"POST request - rental car data: {rental.model_dump()}")
    
    car_id = rental.car_id
    customer_name = rental.customer_name
    start_date = rental.start_date
    end_date = rental.end_date
    
    if end_date < start_date:
        logger.warning(f"POST request - rental failed: end_date {end_date} is before start_date {start_date}")
        return {"error": f"end_date {end_date} is before start_date {start_date}"}
    
    db = session_local()
    car = db.get(Car, car_id)   
    
    if car is None:
        logger.warning(f"POST request - rental failed: car id {car_id} not found")
        db.close()
        return {"error": f"Car id {car_id} doesn't exists"}

    if car.status != "available":
        logger.warning(f"POST request - rental failed: car id {car_id} is not available")
        db.close()
        return {"error": f"Car id {car_id} is not available"}

    car.status = "rented"

    new_rental = Rental(
        car_id=car_id,
        customer_name=customer_name,
        start_date=start_date,
        end_date=end_date
    )

    db.add(new_rental)
    db.commit()
    db.refresh(new_rental)

    result = new_rental.get_json()
    logger.info(
        f"POST request - rental created: id={new_rental.id}, car_id={car_id}, customer={customer_name}, start_date={start_date}, end_date={end_date}"
    )
    db.close()

    update_metrics()
    return result

# End rental
@app.post("/rentals/{rental_id}/end")
def end_rental(rental_id: int):
    logger.info(f"POST request - end rental id: {rental_id}")
    db = session_local()
    rental = db.get(Rental, rental_id)

    if rental is None:
        logger.warning(f"POST request - end rental failed: rental id {rental_id} not found")
        db.close()
        return {"error": f"Rental id {rental_id} doesn't exists"}

    # Using relationship
    if rental.car.status == "available":
        logger.warning(f"POST request - end rental failed: car id {rental.car.id} is already available")
        db.close()
        return {"error": f"Car id {rental.car.id} is already available"}
    
    rental.car.status = "available"
    db.commit()

    result = {
        "rental_id": rental_id,
        "car": rental.car.get_json()
    }
    logger.info(f"POST request - rental ended: rental_id={rental.id}, car_id={rental.car.id}")

    db.close()
    update_metrics()
    return result

# Get metrics
@app.get("/metrics")
def metrics():
    return Response(
        generate_latest(), # Generate metrics info
        media_type=CONTENT_TYPE_LATEST # response format - 'Content-Type: text/plain'
    )
