from . import BoolFieldV2, SwitchField, FieldName


class SwitchFieldV2(BoolFieldV2, SwitchField):
    """Writeable BoolFieldV2 (OFF = 0 or 3) with an optional separate write address.

    Some registers are read from one address and written to another, e.g. the AC
    output of the AC2A: state is read from 1509, but the command has to be sent to
    2011. Only `address` is polled, `write_address` is never read.
    """

    def __init__(
        self,
        name: FieldName,
        address: int,
        write_address: int | None = None,
        true_values: tuple[int, ...] = (1,),
    ):
        super().__init__(name, address, true_values=true_values)
        self.write_address = write_address

    def get_write_address(self) -> int:
        if self.write_address is not None:
            return self.write_address
        return self.address
