"""Log of the exchanges with the engraver, without personal data: it can be copied to ask for help.

Hidden: password and name of the Wi-Fi network (ESP32 boards, Longer Ray5, Grbl_ESP32, ESP3D… give them in clear
text in "$I" and receive them in their commands), IP and MAC addresses, user name in paths. exchange_logger()
returns a logger that hides them before any recording, whatever the output (memory, file, console), error
tracebacks included; hide_in_record can also be added to an output that receives other logs. What is sent to the
engraver, the analysis of its replies, the paths used and the interface do not go through here.
"""
import ipaddress
import logging
import os
import re

MASK = "********"           # always the same length: it says nothing about that of the value

# A password or a network name may contain ":", "]" or spaces: it extends to a known field of the
# same line, to the final "]" or to the end of the line. When in doubt, too much text is masked rather than too little.
_VALUE_END = (r'(?=:(?:Mode|[A-Z_/]*SS(?:ID|DI)|IP|MAC|RSSI|Signal|Channel|Status|[A-Z_/]*Password)=|\s»\s:'
              r'|"?\]?\s*$)')
_WIFI_RE = re.compile(
    r'((?:password|passwd|passphrase|ss(?:id|di))"?\s*[=:]\s*"?'
    # More common words: ":" only after a quote (JSON), otherwise "{key: … }" in a traceback would be masked.
    r'|(?<![a-z])(?:pwd|pass|psk|key)(?:"\s*:|\s*=)\s*"?'
    # ESP3D: joined network (100, 101), access point (105, 106), account passwords (550, 551).
    r'|[\[$]ESP(?:10[0156]|55[01])(?:\]|=)'
    r'|\[MSG:Connecting (?:to )?)'                     # Grbl_ESP32: "[MSG:Connecting network]"
    r'.*?' + _VALUE_END, re.IGNORECASE | re.MULTILINE)
_ACCESS_POINT_RE = re.compile(r'(\[MSG:Local access point ).*(?= started)', re.IGNORECASE)
# No other digit or group attached: a certificate fingerprint or a version are not addresses.
_MAC_RE = re.compile(r'(?<![\w:-])[0-9a-f]{2}([:-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}(?!\w|[:-][0-9a-f]{2}(?!\w))'
                     r'|(?<=MAC[=:])[0-9a-f]{12}(?!\w)', re.IGNORECASE)
_IP_RE = re.compile(r'(?<![\w.-])(?<!version )(?:\d{1,3}\.){3}\d{1,3}(?!\w|\.\d)'
                    r'|(?<![\w:.])(?=[0-9a-f:]*[0-9a-f]{3}:)[0-9a-f]{0,4}(?::[0-9a-f]{0,4}){2,7}(?![\w:])',
                    re.IGNORECASE)
# User name of a path, doubled "\\" (repr) included; it may contain spaces and an apostrophe.
_USER_RE = re.compile(r'''([\\/]+(?:home|users)[\\/]+)'''
                      r'''(?:[^\\/:*?"<>|\r\n]+(?=[\\/])|[^\\/:*?"'<>|\r\n]+)''', re.IGNORECASE)


def _hide_ip(match):
    """The addresses of the machine itself (127.0.0.1, ::1, 0.0.0.0) say nothing about the user."""
    try:
        address = ipaddress.ip_address(match.group())
    except ValueError:                  # time "11:05:48", version "10.0.26300.1"…
        return match.group()
    return match.group() if address.is_loopback or address.is_unspecified else MASK


def hide_private_data(value):
    """`value` without personal data (MASK in their place); lists, tuples and dictionaries are walked through, an
    exception or a path becomes its text, the rest (numbers, None…) is returned as is.

    Args:
        value: anything about to be logged.

    Returns:
        The value with personal data replaced by `MASK`.
    """
    if isinstance(value, (BaseException, os.PathLike)):
        value = str(value)
    if isinstance(value, str):
        value = _WIFI_RE.sub(lambda match: match.group(1) + MASK, value)
        value = _ACCESS_POINT_RE.sub(lambda match: match.group(1) + MASK, value)
        value = _IP_RE.sub(_hide_ip, _MAC_RE.sub(MASK, value))
        return _USER_RE.sub(lambda match: match.group(1) + MASK, value)
    if isinstance(value, list):
        return [hide_private_data(item) for item in value]
    if isinstance(value, tuple):
        return tuple(hide_private_data(item) for item in value)
    if isinstance(value, dict):
        return {key: hide_private_data(item) for key, item in value.items()}
    return value


def hide_in_record(record):
    """Log filter: hides the message, its values and the error traceback; keeps all messages.

    Args:
        record: `logging.LogRecord`, modified in place.

    Returns:
        Always True: the record is kept.
    """
    record.msg, record.args = hide_private_data(record.msg), hide_private_data(record.args)
    if record.exc_info and not record.exc_text:
        # Traceback text prepared here: the outputs reuse exc_text as is instead of rebuilding it.
        record.exc_text = logging.Formatter().formatException(record.exc_info)
    record.exc_text = hide_private_data(record.exc_text)
    record.stack_info = hide_private_data(record.stack_info)
    return True


def exchange_logger(name):
    """Logger `name`, personal data hidden. Each module that writes engraver lines or paths gets it here (a filter
    does not apply to child loggers).

    Args:
        name: name of the logger.

    Returns:
        The logger, with the privacy filter.
    """
    logger = logging.getLogger(name)
    logger.addFilter(hide_in_record)       # no effect if already there
    return logger
