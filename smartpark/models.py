"""Domain models for the City of Moondalup SmartPark system."""

from datetime import datetime
import json
from pathlib import Path
from typing import Dict, List, Optional


class Car:
    """Represents a vehicle entering or exiting the carpark."""

    def __init__(
        self,
        license_plate: str,
        model: str = "Unknown",
        entry_time: Optional[datetime] = None,
    ) -> None:
        """Initialise a Car instance with plate, model, and entry timestamp."""
        if not license_plate or not license_plate.strip():
            raise ValueError("License plate must be a non-empty string.")
        self.license_plate: str = license_plate.strip().upper()
        self.model: str = model
        self.entry_time: datetime = entry_time or datetime.now()
        self.exit_time: Optional[datetime] = None

    def mark_exit(self, exit_time: Optional[datetime] = None) -> None:
        """Record the timestamp when the car exits the carpark."""
        self.exit_time = exit_time or datetime.now()

    def __repr__(self) -> str:
        """Return a developer-friendly string representation of the car."""
        return (
            f"Car(license_plate={self.license_plate!r}, "
            f"model={self.model!r}, entry_time={self.entry_time.isoformat()})"
        )


class Carpark:
    """Manages parking bays, vehicle tracking, logging, and status reporting."""

    def __init__(
        self,
        location: str,
        total_spaces: int,
        name: str = "moondalup-carpark",
        temperature: float = 22.0,
        log_file: str = "carpark_activity.log",
    ) -> None:
        """Initialise a Carpark with capacity, temperature, and log destination."""
        if total_spaces < 0:
            raise ValueError("Total spaces cannot be negative.")
        self.name: str = name
        self.location: str = location
        self.total_spaces: int = total_spaces
        self.temperature: float = float(temperature)
        self.log_file: Path = Path(log_file)
        self.parked_cars: Dict[str, Car] = {}
        self.history: List[Car] = []

    @classmethod
    def from_config(
        cls,
        config_path: str = "config.json",
        log_file: str = "carpark_activity.log",
    ) -> "Carpark":
        """Create a Carpark instance by reading settings from a JSON config file."""
        path = Path(config_path)
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if "CarParks" in data and isinstance(data["CarParks"], list) and data["CarParks"]:
            park_cfg = data["CarParks"][0]
        else:
            park_cfg = data

        name = park_cfg.get("name", "moondalup-carpark")
        location = park_cfg.get("location", "moondalup")
        total_spaces = int(park_cfg.get("total-spaces", park_cfg.get("total_spaces", 100)))
        temperature = float(park_cfg.get("temperature", 22.0))

        carpark = cls(
            location=location,
            total_spaces=total_spaces,
            name=name,
            temperature=temperature,
            log_file=log_file,
        )

        initial_cars = int(park_cfg.get("total-cars", park_cfg.get("total_cars", 0)))
        for idx in range(min(initial_cars, total_spaces)):
            plate = f"INIT-{idx + 1:03d}"
            carpark.parked_cars[plate] = Car(license_plate=plate)

        return carpark

    @property
    def total_cars(self) -> int:
        """Return the current count of cars parked in the carpark."""
        return len(self.parked_cars)

    @property
    def available_spaces(self) -> int:
        """Return the number of free parking bays, clamped at zero."""
        return max(0, self.total_spaces - len(self.parked_cars))

    def log_event(self, message: str) -> None:
        """Append a timestamped activity message to the carpark log file."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.log_file.open("a", encoding="utf-8") as file:
            file.write(f"[{timestamp}] {message}\n")

    def incoming_car(
        self,
        license_plate: str,
        model: str = "Unknown",
        temperature: Optional[float] = None,
    ) -> bool:
        """Register an incoming car if bays are available and plate is not inside."""
        if temperature is not None:
            self.update_temperature(temperature)

        normalized_plate = license_plate.strip().upper()
        if not normalized_plate:
            self.log_event("REJECTED ENTRY: Empty license plate.")
            return False

        if normalized_plate in self.parked_cars:
            self.log_event(f"REJECTED ENTRY: {normalized_plate} already parked.")
            return False

        if self.available_spaces <= 0:
            self.log_event(f"REJECTED ENTRY (FULL): {normalized_plate} denied entry.")
            return False

        car = Car(license_plate=normalized_plate, model=model)
        self.parked_cars[normalized_plate] = car
        self.log_event(
            f"ENTERED: {normalized_plate} ({model}) | "
            f"Available: {self.available_spaces}/{self.total_spaces} | "
            f"Temp: {self.temperature:.1f}C"
        )
        return True

    def outgoing_car(
        self,
        license_plate: str,
        temperature: Optional[float] = None,
    ) -> bool:
        """Register an exiting car only if it is currently recorded inside."""
        if temperature is not None:
            self.update_temperature(temperature)

        normalized_plate = license_plate.strip().upper()
        car = self.parked_cars.pop(normalized_plate, None)
        if car is None:
            self.log_event(
                f"IGNORED EXIT: Unrecognised vehicle {normalized_plate or 'UNKNOWN'}."
            )
            return False

        car.mark_exit()
        self.history.append(car)
        self.log_event(
            f"EXITED: {normalized_plate} | "
            f"Available: {self.available_spaces}/{self.total_spaces} | "
            f"Temp: {self.temperature:.1f}C"
        )
        return True

    def update_temperature(self, temperature: float) -> None:
        """Update the latest temperature reading from the carpark sensors."""
        self.temperature = float(temperature)

    def parse_sensor_message(self, payload: str) -> bool:
        """Parse a sensor event message (JSON or 'event,plate,temp') and apply it."""
        text = payload.strip()
        if not text:
            return False

        if text.startswith("{"):
            data = json.loads(text)
            event = str(data.get("event", "")).lower()
            plate = str(data.get("license_plate", data.get("plate", "")))
            model = str(data.get("model", "Unknown"))
            temp = data.get("temperature")
        else:
            parts = [part.strip() for part in text.split(",")]
            event = parts[0].lower()
            plate = parts[1] if len(parts) > 1 else ""
            temp = float(parts[2]) if len(parts) > 2 and parts[2] else None
            model = "Unknown"

        if event in {"enter", "entered", "entry"}:
            return self.incoming_car(plate, model=model, temperature=temp)
        if event in {"exit", "exited"}:
            return self.outgoing_car(plate, temperature=temp)
        return False

    def format_status(self) -> str:
        """Return a formatted status block showing spaces, temperature, and time."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        availability = (
            "FULL"
            if self.available_spaces == 0
            else f"{self.available_spaces} / {self.total_spaces}"
        )
        return (
            f"=== {self.name} ({self.location.title()}) ===\n"
            f"Available Spaces : {availability}\n"
            f"Temperature      : {self.temperature:.1f} C\n"
            f"Current Time     : {now_str}"
        )
