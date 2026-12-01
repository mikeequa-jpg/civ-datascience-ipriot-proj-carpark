"""Simulated entry and exit sensors for the SmartPark carpark."""

from typing import Optional
from smartpark.models import Carpark


class Sensor:
    """Base sensor class connected to a Carpark instance."""

    def __init__(self, name: str, carpark: Carpark) -> None:
        """Initialise the sensor with an identifier and target carpark."""
        self.name: str = name
        self.carpark: Carpark = carpark


class EntrySensor(Sensor):
    """Detects vehicles entering the carpark and notifies the Carpark manager."""

    def detect_car(
        self,
        license_plate: str,
        model: str = "Unknown",
        temperature: Optional[float] = None,
    ) -> bool:
        """Trigger an entry event for the detected vehicle."""
        return self.carpark.incoming_car(
            license_plate=license_plate,
            model=model,
            temperature=temperature,
        )


class ExitSensor(Sensor):
    """Detects vehicles leaving the carpark and notifies the Carpark manager."""

    def detect_car(
        self,
        license_plate: str,
        temperature: Optional[float] = None,
    ) -> bool:
        """Trigger an exit event for the detected vehicle."""
        return self.carpark.outgoing_car(
            license_plate=license_plate,
            temperature=temperature,
        )
