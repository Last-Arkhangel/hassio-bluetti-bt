import struct
from decimal import Decimal

from . import DecimalField, FieldName


class DecimalAutoScaleField(DecimalField):
    """Decimal field whose scale depends on the raw value.

    Some devices report the same value with different scaling (e.g. AC input
    voltage as 2300 or as 230). Raw values above `threshold` are divided by
    10^scale, values up to `threshold` are used as they are.
    """

    def __init__(
        self,
        name: FieldName,
        address: int,
        scale: int = 1,
        threshold: int = 500,
        multiplier: float = 1,
        min: Decimal | None = None,
        max: Decimal | None = None,
    ):
        super().__init__(name, address, scale, multiplier, min, max)
        self.threshold = threshold

    def parse(self, data: bytes) -> Decimal:
        raw = struct.unpack("!H", data)[0]
        val = Decimal(raw)

        if raw > self.threshold:
            val = val / 10**self.scale

        return val * Decimal(self.multiplier)
