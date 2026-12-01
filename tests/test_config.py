import json
import unittest
from smartpark.models import Carpark


def parse_config(config_data: dict) -> dict:
    park = config_data["CarParks"][0] if "CarParks" in config_data else config_data
    return {
        "location": park.get("location", ""),
        "total_spaces": int(park.get("total-spaces", park.get("total_spaces", 0))),
    }


class TestConfigParsing(unittest.TestCase):
    def test_parse_config_has_correct_location_and_spaces(self) -> None:
        config_string = '{"CarParks": [{"name": "moondalup-city-square", "total-spaces": 192, "total-cars": 0, "location": "Moondalup City Square Parking"}]}'
        config = json.loads(config_string)
        parking_lot = parse_config(config)
        self.assertEqual(parking_lot["location"], "Moondalup City Square Parking")
        self.assertEqual(parking_lot["total_spaces"], 192)
        carpark = Carpark(location=parking_lot["location"], total_spaces=parking_lot["total_spaces"])
        self.assertEqual(carpark.available_spaces, 192)


if __name__ == "__main__":
    unittest.main()
