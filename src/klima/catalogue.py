"""The indicators of the service: file name part, factor to the unit, names and colour ranges."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Indicator:
    key: str
    file_part: str
    scale: float
    unit: str
    name_en: str
    name_de: str
    colours: str
    mean_range: tuple[float, float]
    change_range: float


INDICATORS = {
    i.key: i
    for i in (
        Indicator(
            "hot_days",
            "hot_days",
            1.0,
            "days",
            "Hot days (maximum of 30 °C or more)",
            "Heiße Tage (Höchstwert ab 30 °C)",
            "YlOrRd",
            (0, 20),
            12,
        ),
        Indicator(
            "summer_days",
            "summer_days",
            1.0,
            "days",
            "Summer days (maximum of 25 °C or more)",
            "Sommertage (Höchstwert ab 25 °C)",
            "YlOrRd",
            (0, 60),
            25,
        ),
        Indicator(
            "frost_days",
            "frost_days",
            1.0,
            "days",
            "Frost days (minimum below 0 °C)",
            "Frosttage (Tiefstwert unter 0 °C)",
            "Blues",
            (40, 160),
            35,
        ),
        Indicator(
            "air_temperature_mean", "air_temp_mean", 0.1, "°C", "Mean air temperature", "Mittlere Lufttemperatur", "RdYlBu_r", (2, 13), 1.6
        ),
        Indicator("precipitation", "precipitation", 1.0, "mm", "Annual precipitation", "Jahresniederschlag", "YlGnBu", (450, 1600), 200),
    )
}
PERIODS = {"ref": (1961, 1990), "new": (1991, 2020)}
