"""Unit tests for the SmartPark Car and Carpark classes."""

import json
from pathlib import Path
import tempfile
import unittest

from smartpark.models import Car, Carpark
from smartpark.sensors import EntrySensor, ExitSensor


class TestSmartPark(unittest.TestCase):
    """Test suite covering entry, exit, capacity limits, config, and logging."""

    def setUp(self) -> None:
        """Create a temporary directory and fresh Carpark before each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.log_path = Path(self.temp_dir.name) / "test_activity.log"
        self.carpark = Carpark(
            location="moondalup",
            total_spaces=2,
            name="test-park",
            temperature=24.5,
            log_file=str(self.log_path),
        )
        self.entry_sensor = EntrySensor("sensor1", self.carpark)
        self.exit_sensor = ExitSensor("sensor2", self.carpark)

    def tearDown(self) -> None:
        """Clean up temporary files after each test."""
        self.temp_dir.cleanup()

    def test_incoming_car_decrements_available_spaces(self) -> None:
        """A valid incoming car decreases available spaces by one."""
        result = self.entry_sensor.detect_car("1ABC123", model="Mazda 3")
        self.assertTrue(result)
        self.assertEqual(self.carpark.available_spaces, 1)
        self.assertEqual(self.carpark.total_cars, 1)

    def test_no_negative_spaces_when_carpark_full(self) -> None:
        """Cars arriving when full are rejected and spaces stay at zero."""
        self.assertTrue(self.entry_sensor.detect_car("1ABC111"))
        self.assertTrue(self.entry_sensor.detect_car("1ABC222"))
        self.assertEqual(self.carpark.available_spaces, 0)

        self.assertFalse(self.entry_sensor.detect_car("1ABC333"))
        self.assertEqual(self.carpark.available_spaces, 0)
        self.assertEqual(self.carpark.total_cars, 2)

    def test_outgoing_car_frees_space_and_ignores_unrecognised(self) -> None:
        """Only cars currently inside free a space on exit."""
        self.entry_sensor.detect_car("1XYZ999")
        self.assertEqual(self.carpark.available_spaces, 1)

        # Unrecognised car should not change available spaces
        self.assertFalse(self.exit_sensor.detect_car("9FAKE00"))
        self.assertEqual(self.carpark.available_spaces, 1)

        # Registered car exits cleanly
        self.assertTrue(self.exit_sensor.detect_car("1XYZ999"))
        self.assertEqual(self.carpark.available_spaces, 2)

        # Exiting a second time is ignored
        self.assertFalse(self.exit_sensor.detect_car("1XYZ999"))
        self.assertEqual(self.carpark.available_spaces, 2)

    def test_from_config_loads_json(self) -> None:
        """Carpark.from_config reads total spaces, name, and location from JSON."""
        cfg_file = Path(self.temp_dir.name) / "config.json"
        cfg_data = {
            "CarParks": [
                {
                    "name": "raf-park-international",
                    "total-spaces": 50,
                    "total-cars": 3,
                    "location": "moondalup",
                }
            ]
        }
        cfg_file.write_text(json.dumps(cfg_data), encoding="utf-8")

        park = Carpark.from_config(str(cfg_file), log_file=str(self.log_path))
        self.assertEqual(park.name, "raf-park-international")
        self.assertEqual(park.location, "moondalup")
        self.assertEqual(park.total_spaces, 50)
        self.assertEqual(park.total_cars, 3)
        self.assertEqual(park.available_spaces, 47)

    def test_activity_logging_and_status_display(self) -> None:
        """Events are logged to disk and display includes spaces, temp, and time."""
        self.entry_sensor.detect_car("1LOG777", temperature=26.0)
        status = self.carpark.format_status()
        self.assertIn("1 / 2", status)
        self.assertIn("26.0 C", status)
        self.assertTrue(self.log_path.exists())
        log_text = self.log_path.read_text(encoding="utf-8")
        self.assertIn("ENTERED: 1LOG777", log_text)

    def test_car_validation(self) -> None:
        """Car raises ValueError when initialized with a blank license plate."""
        with self.assertRaises(ValueError):
            Car("   ")


if __name__ == "__main__":
    unittest.main()
