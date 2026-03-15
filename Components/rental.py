from sqlalchemy import Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship
from .database import base

class Rental(base):
    # Define table names
    __tablename__ = "rentals"

    # Define table columns
    id = Column(Integer, primary_key=True, index=True) # Primary_key - chronological counter
    car_id = Column(Integer, ForeignKey("cars.id"), nullable=False) # ForeignKey - relationship recognizer
    customer_name = Column(String, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False) 

    # Make relationship based on ForeignKey
    car = relationship("Car", back_populates="rentals") # back_populates - Two-way relationship

    def get_json(self):
        return {
            "id": self.id,
            "car_id": self.car_id,
            "customer_name": self.customer_name,
            "start_date": self.start_date,
            "end_date": self.end_date
        } 