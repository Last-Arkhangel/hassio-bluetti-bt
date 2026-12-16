from enum import Enum, unique


@unique
class ChargingMode(Enum):
    STANDARD = 0
    SILENT = 1
    TURBO = 2
    CUSTOM = 4


@unique
class ChargingModeBasic(Enum):
    """Charging modes without CUSTOM, for devices that only know these three."""

    STANDARD = 0
    SILENT = 1
    TURBO = 2
