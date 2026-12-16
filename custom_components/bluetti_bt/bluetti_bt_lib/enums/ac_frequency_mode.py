from enum import Enum, unique


@unique
class AcFrequencyMode(Enum):
    """AC output frequency setting (register values as used by the AC2A)."""

    HZ50 = 0
    HZ60 = 1
