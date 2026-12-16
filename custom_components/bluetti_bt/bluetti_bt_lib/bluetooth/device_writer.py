import asyncio
import contextlib
import logging
from typing import Any

from bleak import BleakClient
from bleak.exc import BleakError

from .device_reader import DeviceReader, DeviceReaderConfig
from ..const import WRITE_UUID
from ..base_devices import BluettiDevice
from ..utils.privacy import mac_loggable


class DeviceWriterConfig:
    def __init__(self, timeout: int = 15, use_encryption: bool = False):
        self.timeout = timeout
        self.use_encryption = use_encryption


class DeviceWriter:
    """Writes a single value over an already connected client.

    `lock` is optional: pass it only if nobody else is holding it already. When the
    caller serializes access to the device itself (connect, write and disconnect under
    one lock), leave it out, otherwise the writer would wait for a lock its own
    caller holds.
    """

    def __init__(
        self,
        bleak_client: BleakClient,
        bluetti_device: BluettiDevice,
        config: DeviceWriterConfig = DeviceWriterConfig(),
        lock: asyncio.Lock | None = None,
    ):
        self.client = bleak_client
        self.bluetti_device = bluetti_device
        self.config = config
        self.polling_lock = lock

        self.logger = logging.getLogger(
            f"{__name__}.{mac_loggable(bleak_client.address).replace(':', '_')}"
        )

    def _guard(self):
        if self.polling_lock is None:
            return contextlib.nullcontext()
        return self.polling_lock

    async def write(self, field: str, value: Any) -> bool:
        """Write a value. Returns True if it was sent (and, with encryption, confirmed)."""
        available_fields = [f.name for f in self.bluetti_device.fields]
        if field not in available_fields:
            self.logger.error("Field not supported")
            return False

        command = self.bluetti_device.build_write_command(field, value)

        if command is None:
            self.logger.error("Field is not writeable")
            return False

        if self.config.use_encryption:
            if not self.bluetti_device.supports_encrypted_writes:
                self.logger.error("Encrypted writes are not supported for this device")
                return False

            return await self._write_encrypted(command)

        self.logger.debug("Writing to device register")

        async with self._guard():
            try:
                async with asyncio.timeout(self.config.timeout):
                    if not self.client.is_connected:
                        self.logger.debug("Connecting to device")
                        await self.client.connect()

                    self.logger.debug("Connected to device")

                    self.logger.debug("Writing command: %s", command)

                    await self.client.write_gatt_char(
                        WRITE_UUID,
                        bytes(command),
                    )

                    self.logger.debug("Write successful")
                    return True

            except TimeoutError:
                self.logger.warning("Timeout")
            except BleakError as err:
                self.logger.warning("Bleak error: %s", err)
            except BaseException as err:
                self.logger.warning("Unknown error: %s", err)

        return False

    async def _write_encrypted(self, command) -> bool:
        """Do the encryption handshake and send the encrypted write command.

        Reuses the handshake and AES handling of the DeviceReader, so reads and writes
        always use the very same implementation.
        """
        self.logger.debug("Writing to device register (encrypted)")

        reader = DeviceReader(
            self.client.address,
            self.bluetti_device,
            asyncio.get_running_loop().create_future,
            DeviceReaderConfig(self.config.timeout, True),
            ble_client=self.client,
        )

        async with self._guard():
            try:
                return await reader.write(command)
            except BaseException as err:
                self.logger.warning("Unknown error: %s", err)
                return False
