from typing import Any

from . import UIntField, FieldName


class NumberField(UIntField):
    """Writeable integer register with a limited range (shown as a number/slider).

    The range only applies to writes. Reads are never filtered by it, so a value
    reported by the device outside of the range does not make the entity unavailable.
    """

    def __init__(
        self,
        name: FieldName,
        address: int,
        min_value: int,
        max_value: int,
        step: int = 1,
    ):
        super().__init__(name, address)
        self.min_value = min_value
        self.max_value = max_value
        self.step = step

    def is_writeable(self) -> bool:
        return True

    def allowed_write_type(self, value: Any) -> bool:
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and self.min_value <= value <= self.max_value
        )
