import struct

from . import DeviceRegister, RegisterAction


class WriteableRegister(DeviceRegister):
    def __init__(self, address: int, value: int):
        super().__init__(RegisterAction.WRITE, struct.pack("!HH", address, value))
        self.address = address
        self.value = value

    def response_size(self):
        return 8

    def parse_response(self, response: bytes):
        return bytes(response[4:6])

    def is_acknowledged(self, response: bytes) -> bool:
        """True if the device echoed this exact write (function 0x06, same address and value)."""
        return (
            len(response) >= 6
            and response[1] == RegisterAction.WRITE.value
            and bytes(response[2:6]) == bytes(self.cmd[2:6])
        )

    def __repr__(self):
        return f"WriteableRegister(address={self.address}, value={self.value:#04x})"
