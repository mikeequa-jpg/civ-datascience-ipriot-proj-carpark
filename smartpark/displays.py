"""Display outputs for driver parking availability, temperature, and time."""

from pathlib import Path
from smartpark.models import Carpark


class ConsoleDisplay:
    """Renders real-time carpark status directly to the console."""

    def __init__(self, carpark: Carpark) -> None:
        """Initialise the console display with a Carpark instance."""
        self.carpark: Carpark = carpark

    def update(self) -> str:
        """Format, print, and return the current carpark display output."""
        output = self.carpark.format_status()
        print(f"\n{output}\n")
        return output


class TextFileDisplay:
    """Writes carpark status to a text file for screen-reader accessibility."""

    def __init__(self, file_path: str = "carpark_display.txt") -> None:
        """Initialise the text file display with a target file path."""
        self.file_path: Path = Path(file_path)

    def show_message(self, message: str) -> None:
        """Write the formatted status text to disk."""
        with self.file_path.open("w", encoding="utf-8") as file:
            file.write(message + "\n")

    def update(self, carpark: Carpark) -> str:
        """Render the carpark status and persist it to the text file."""
        output = carpark.format_status()
        self.show_message(output)
        return output
