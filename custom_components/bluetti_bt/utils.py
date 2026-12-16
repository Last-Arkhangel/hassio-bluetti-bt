"""Tools."""


def mac_loggable(mac: str) -> str:
    """Remove parts of the mac address for logging."""
    splitted = mac.split(":")
    return "XX:XX:XX:XX:XX:" + splitted[-1]


def unique_id_logable(unique_id: str) -> str:
    """Remove parts of the unique id for logging."""
    splitted = unique_id.split("_", maxsplit=1)
    serial = splitted[0][:6]
    return serial + "XXXXXXXXXX" + splitted[1]


def controls_enabled(use_encryption: bool, bluetti_device) -> bool:
    """Return True if switches, selects and numbers can be offered for this device.

    Controls need writes. Writes over an encrypted connection are only available for
    devices that explicitly support them.
    """
    return (not use_encryption) or bluetti_device.supports_encrypted_writes
