import struct

from . import BoolField, FieldName


class BoolFieldV2(BoolField):
    """Bool field for V2 devices that report OFF as either 0 or 3.

    - 1       -> True
    - 0 or 3  -> False
    - anything else is unknown and parsed as None (entity becomes unavailable)
      instead of being guessed as OFF.

    A plain BoolField returns None for 3, which breaks switches on devices that
    use 3 for OFF (e.g. the AC output of the AC2A).
    """

    def __init__(
        self,
        name: FieldName,
        address: int,
        true_values: tuple[int, ...] = (1,),
    ):
        super().__init__(name, address)
        self.true_values = true_values

    def parse(self, data: bytes) -> bool | None:
        num = struct.unpack("!H", data)[0]

        if num in self.true_values:
            return True

        if num in (0, 3):
            return False

        return None
