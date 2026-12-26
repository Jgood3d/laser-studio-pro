"""Serial ports offered to connect to the engraver (the last port used is remembered by controllers/engraver.py, in
the Laser Studio preferences).

On Linux, pyserial also lists the "virtual" serial ports of the motherboard (/dev/ttyS0 to ttyS31), with no
hardware behind them: their description is "n/a". They are hidden, otherwise one of them comes first in the list
and you connect to it without knowing: the port opens, but nobody replies.

    labels = port_labels(serial.tools.list_ports.comports())
    # ["/dev/ttyUSB0 - USB Serial", "/dev/ttyACM0 - ...", "COM3 - ..."]
"""

import re

# Vitesses de liaison les plus courantes des graveurs GRBL : 115200 pour la plupart, 250000 pour certaines
# cartes, 9600 à 57600 pour d'anciennes ; une autre valeur peut être tapée dans la liste.
COMMON_BAUDRATES = (9600, 19200, 38400, 57600, 115200, 230400, 250000, 460800, 921600)
DEFAULT_BAUDRATE = 115200


def is_usable(port):
    """False for a port with no hardware behind it (description "n/a").

    Args:
        port: port description object of `serial.tools.list_ports`.

    Returns:
        True if there is hardware behind it.
    """
    return (port.description or "").strip().lower() != "n/a"


def is_usb(port):
    """True for a USB port (known vendor id, or ttyUSB / ttyACM / cu.usb* name): that is where an engraver is plugged
    in.

    Args:
        port: port description object of `serial.tools.list_ports`.

    Returns:
        True for a USB port.
    """
    if getattr(port, "vid", None) is not None:
        return True
    return bool(re.search(r"ttyUSB|ttyACM|usb", port.device, re.IGNORECASE))


def _natural_key(device):
    """"ttyUSB10" after "ttyUSB2"."""
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", device)]


def port_labels(ports):
    """"port - description" labels of the usable ports, USB ports first, then the others; each group in natural order
    of the names.

    Args:
        ports: port description objects of `serial.tools.list_ports`.

    Returns:
        The labels, in display order.
    """
    usable = [p for p in ports if is_usable(p)]
    usable.sort(key=lambda p: (not is_usb(p), _natural_key(p.device)))
    return [f"{p.device} - {p.description}" for p in usable]


def preferred_index(labels, wanted):
    """Index of the label whose port is `wanted`, otherwise 0 (first port, a USB one if there is one).

    Args:
        labels: labels made by `port_labels`.
        wanted: device name to find, None or empty for no preference.

    Returns:
        An index into `labels`.
    """
    if wanted:
        for index, label in enumerate(labels):
            if port_of(label) == wanted:
                return index
    return 0


def port_of(label):
    """"/dev/ttyUSB0 - USB Serial" -> "/dev/ttyUSB0".

    Args:
        label: label made by `port_labels`.

    Returns:
        The device name.
    """
    return label.split(" - ")[0]

