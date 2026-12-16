"""Writing values to a Bluetti device."""

from __future__ import annotations

import asyncio
import logging
from typing import Any


from bleak import BleakScanner
from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .bluetti_bt_lib import BluettiDevice, DeviceWriter
from .bluetti_bt_lib.bluetooth.device_writer import DeviceWriterConfig
from .coordinator import PollingCoordinator
from .utils import mac_loggable

# Time the device needs to apply a value before it is read back again.
# Reading too early can show (and even reset to) the old value.
WRITE_SETTLE_SECONDS = 3

WRITE_TIMEOUT = 15
# The encryption handshake takes a few seconds on top
WRITE_TIMEOUT_ENCRYPTED = 30


async def async_write_field(
    hass: HomeAssistant,
    coordinator: PollingCoordinator,
    bluetti_device: BluettiDevice,
    lock: asyncio.Lock,
    field_name: str,
    value: Any,
    logger: logging.Logger = logging.getLogger(__name__),
) -> None:
    """Write a value to the device and refresh the coordinator afterwards.

    The whole BLE session (connect, write, disconnect) runs under the shared lock, so
    it can never overlap with a polling run: the device only accepts one connection and
    Bluetooth proxies only have a few slots. The connection is always closed before the
    lock is released and before waiting for the device to apply the value.

    Raises HomeAssistantError if the value could not be written.
    """
    address = coordinator.config.address
    use_encryption = coordinator.config.use_encryption
    timeout = WRITE_TIMEOUT_ENCRYPTED if use_encryption else WRITE_TIMEOUT

    # Use the device HA already knows (also via proxies), only scan as a fallback
    device = bluetooth.async_ble_device_from_address(hass, address, connectable=True)
    if device is None:
        device = await BleakScanner.find_device_by_address(address, timeout=5)

    if device is None:
        logger.warning("Device %s not found for write", mac_loggable(address))
        raise HomeAssistantError("Bluetti device not found")

    written = False

    async with lock:
        client = None
        try:
            # Connecting and writing share one budget, a stuck connect must not block
            async with asyncio.timeout(timeout + 15):
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    device,
                    device.name or "Unknown Device",
                    max_attempts=5,
                )

                if not client.is_connected:
                    raise HomeAssistantError("Could not connect to the Bluetti device")

                # The lock is already held here, so the writer must not take it again
                writer = DeviceWriter(
                    client,
                    bluetti_device,
                    DeviceWriterConfig(timeout, use_encryption),
                )
                written = await writer.write(field_name, value)

        except TimeoutError as err:
            logger.error("Timed out writing to device %s", mac_loggable(address))
            raise HomeAssistantError("Timed out writing to the Bluetti device") from err
        except BleakError as err:
            logger.warning("Bleak error while writing: %s", err)
            raise HomeAssistantError(f"Bluetooth error: {err}") from err
        finally:
            if client is not None:
                try:
                    await client.disconnect()
                except Exception as err:  # pylint: disable=broad-except
                    logger.debug("Error while disconnecting: %s", err)

    if not written:
        raise HomeAssistantError("The Bluetti device did not accept the value")

    # Only wait after the connection is closed
    await asyncio.sleep(WRITE_SETTLE_SECONDS)
    await coordinator.async_request_refresh()
