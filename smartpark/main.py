"""Interactive CLI entry point for the City of Moondalup SmartPark POC."""

from smartpark.displays import ConsoleDisplay, TextFileDisplay
from smartpark.models import Carpark
from smartpark.sensors import EntrySensor, ExitSensor


def main() -> None:
    """Run the interactive carpark sensor simulator."""
    carpark = Carpark.from_config("config.json")
    entry_sensor = EntrySensor("sensor1", carpark)
    exit_sensor = ExitSensor("sensor2", carpark)
    console_display = ConsoleDisplay(carpark)
    file_display = TextFileDisplay("carpark_display.txt")

    console_display.update()
    file_display.update(carpark)

    while True:
        action = input(
            "Enter 'e' (car enter), 'x' (car exit), 't' (update temp), or 'q' (quit): "
        ).strip().lower()

        if action == "e":
            plate = input("License plate: ").strip()
            model = input("Car model (optional): ").strip() or "Unknown"
            if entry_sensor.detect_car(plate, model=model):
                print(f"Car {plate.upper()} entered.")
            else:
                print(f"Entry rejected for {plate.upper() or 'blank plate'}.")
        elif action == "x":
            plate = input("License plate: ").strip()
            if exit_sensor.detect_car(plate):
                print(f"Car {plate.upper()} exited.")
            else:
                print(f"Exit ignored: {plate.upper() or 'blank plate'} is not parked.")
        elif action == "t":
            raw_temp = input("New temperature (C): ").strip()
            try:
                carpark.update_temperature(float(raw_temp))
            except ValueError:
                print("Invalid temperature reading.")
                continue
        elif action == "q":
            print("Shutting down SmartPark monitor.")
            break
        else:
            print("Invalid option. Choose 'e', 'x', 't', or 'q'.")
            continue

        console_display.update()
        file_display.update(carpark)


if __name__ == "__main__":
    main()
