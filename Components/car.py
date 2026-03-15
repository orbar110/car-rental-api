from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from .database import base

class Car(base):
    # Define table names
    __tablename__ = "cars"

    # Define table columns
    id = Column(Integer, primary_key=True, index=True) # Primary_key - chronological counter
    model = Column(String, nullable=False)
    year = Column(Integer, nullable=False)
    status = Column(String, default="available")

    # Make relationship based on ForeignKey (defined in Rental)
    rentals = relationship("Rental", back_populates="car") # back_populates - Two-way relationship

    def get_json(self):
        return {
            "id": self.id,
            "model": self.model,
            "year": self.year,
            "status": self.status
        }