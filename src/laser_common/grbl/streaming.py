"""Sending a G-Code to GRBL, the part without Qt or serial port: which lines to send, how many GRBL can receive at
once, and what each of its replies means.

GRBL receives the lines in a 127 byte buffer and replies "ok" for each accepted line (or "error:N"). The "character
counting" protocol consists in sending lines as long as their total (bytes sent and not yet acknowledged) fits in
that buffer, then waiting for the "ok". controllers/workers.GCodeStreamerThread does the reads and writes on the
port, at the required pace; this module tells it what to send and how to read the replies. Testable without a
machine.

    stream = CharacterCountingStream(gcode_lines(text))
    while (data := stream.next_to_send()) is not None:
        port.write(data)
        stream.mark_sent()
    if classify(port.readline()) == OK:
        stream.acknowledge()
"""
import math
import re
from collections import deque

# Taille du tampon de réception de GRBL (octets).
RX_BUFFER_SIZE = 127

# Début d'une ligne que GRBL sait lire : un mot G-Code (lettre suivie d'une valeur), une commande « $ »,
# un commentaire « ( », « % » ou une commande temps réel.
_GRBL_LINE_RE = re.compile(r'^(?:[A-Z]\s*[-+.\d]|\$|\(|%|[?!~])', re.IGNORECASE)

# Réponses de GRBL (classify).
EMPTY = "empty"      # ligne vide
OK = "ok"            # ligne acceptée
ERROR = "error"      # « error:N », « ALARM:N » (ou « ERROR: » de certains clones) : ligne refusée, machine à arrêter
STATUS = "status"    # rapport d'état « <Idle|MPos:…> », réponse à « ? »
OTHER = "other"      # message d'information (« [MSG:…] », bannière…)


def gcode_lines(gcode_text):
    """Console lines to send to GRBL. The console mixes the G-Code and the application messages ("Connecté à …"
    (connected to), ">>> Mode laser GRBL …" (GRBL laser mode)): GRBL would refuse those (error:1) and sending would
    stop, so they are discarded like ";" comments.

    Args:
        gcode_text: content of the console.

    Returns:
        The stripped lines to send.
    """
    lines = (line.strip() for line in gcode_text.split('\n'))
    return [line for line in lines if is_sent_line(line)]


def is_sent_line(line):
    """Is the line (already stripped) sent to the engraver? The 2D preview numbers its strokes with the same rule, so
    that engraving tracking lands on the lines GRBL has acknowledged.

    Args:
        line: stripped line.

    Returns:
        True if the line is sent.
    """
    return bool(line) and not line.startswith(';') and _GRBL_LINE_RE.match(line) is not None


def wire_bytes(line):
    """Bytes actually sent for `line`: "G1 X12.5 S300 ; OVERSCAN_END" goes out as "G1X12.5S300". GRBL removes spaces
    and comments itself; on an image, the serial link is often slower than the engraving, every byte counts. A line
    with a comment in parentheses goes out as is.

    Args:
        line: line to send, without the newline.

    Returns:
        The encoded bytes, newline included.
    """
    if "(" not in line:
        line = line.split(";", 1)[0].replace(" ", "").replace("\t", "")
    return (line + "\n").encode("utf-8")


def classify(response):
    """Nature of a GRBL reply (text already decoded and cleaned): EMPTY, OK, ERROR, STATUS or OTHER.

    Args:
        response: decoded and stripped reply.

    Returns:
        One of `EMPTY`, `OK`, `ERROR`, `STATUS`, `OTHER`.
    """
    if not response:
        return EMPTY
    if response == 'ok':
        return OK
    if response.startswith(('error', 'ALARM', 'ERROR:')):
        return ERROR
    if response.startswith('<'):
        return STATUS
    return OTHER


class CharacterCountingStream:
    """Tracking of the sending of `lines`: the next line to send if it fits in GRBL's buffer, the sent lines waiting
    for their "ok", the number of "ok" received.
    """

    def __init__(self, lines, buffer_size=RX_BUFFER_SIZE):
        self.lines = list(lines)
        self.buffer_size = buffer_size
        self.next_index = 0               # prochaine ligne à envoyer
        self.acked = 0                    # « ok » reçus
        self._pending = deque()           # (ligne, octets) envoyées, pas encore acquittées
        self._occupancy = 0

    @property
    def total(self):
        """Number of lines to send."""
        return len(self.lines)

    @property
    def all_sent(self):
        """True if all lines have gone out (some "ok" may still be missing)."""
        return self.next_index >= len(self.lines)

    @property
    def pending(self):
        """Number of sent lines waiting for an "ok"."""
        return len(self._pending)

    @property
    def occupancy(self):
        """Bytes sent and not yet acknowledged (room taken in GRBL's buffer)."""
        return self._occupancy

    @property
    def first_pending(self):
        """Oldest line waiting for an "ok" (the one the next reply is about), or None."""
        return self._pending[0][0] if self._pending else None

    def next_to_send(self):
        """Bytes of the next line (with its newline) if it fits in the buffer, otherwise None. An empty buffer always
        accepts: a line that is too long goes alone.

        Returns:
            The bytes, or None if everything is sent or the buffer is full.
        """
        if self.all_sent:
            return None
        data = wire_bytes(self.lines[self.next_index])
        if self._occupancy + len(data) >= self.buffer_size and self._pending:
            return None
        return data

    def mark_sent(self):
        """The line returned by next_to_send has just been written to the port.

        Returns:
            The line marked as sent.
        """
        line = self.lines[self.next_index]
        size = len(wire_bytes(line))
        self._pending.append((line, size))
        self._occupancy += size
        self.next_index += 1
        return line

    def acknowledge(self):
        """An "ok" was received: frees the oldest pending line. Return False if there was none (unexpected "ok", for
        instance the reply to a command sent before the job).

        Returns:
            True if a line was freed.
        """
        if not self._pending:
            return False
        _line, size = self._pending.popleft()
        self._occupancy -= size
        self.acked += 1
        return True


# Blocs que GRBL garde dans son planificateur après les avoir acquittés (15 sur un ATmega328p, l'Arduino des
# graveurs courants) : ils sont perdus à l'arrêt, la reprise repart donc autant de lignes avant la dernière
# acquittée. Quelques traits sont regravés plutôt qu'un trou laissé dans la gravure.
PLANNER_BLOCKS = 15
_WORD_RE = re.compile(r"([A-Z])\s*([-+]?\d*\.?\d+)", re.IGNORECASE)


# Distance (mm) en dessous de laquelle la position d'arrêt de la tête est « sur » un trait (resume_gcode).
ON_SEGMENT_MM = 0.05


class _GcodeState:
    """State of the G-Code along the lines: units, absolute mode, motion, laser, speed, power, position."""

    def __init__(self):
        self.units, self.absolute, self.motion, self.laser = "G21", True, 0, "M5"
        self.x = self.y = 0.0
        self.feed = self.power = None

    def copy(self):
        state = _GcodeState()
        state.__dict__.update(self.__dict__)
        return state

    def apply(self, line):
        """Advance the state by one sent line; True if it moves the head in X or Y.

        Args:
            line: line sent to GRBL.

        Returns:
            True if the head moves.
        """
        if line.startswith("$"):
            return False
        words = [(letter.upper(), float(value)) for letter, value in _WORD_RE.findall(re.sub(r"\(.*?\)", "", line))]
        moved = False
        for letter, value in words:
            if letter == "G" and value in (0, 1, 2, 3):
                self.motion = int(value)
            elif letter == "G" and value in (20, 21):
                self.units = f"G{int(value)}"
            elif letter == "G" and value in (90, 91):
                self.absolute = value == 90
            elif letter == "M" and value in (3, 4, 5):
                self.laser = f"M{int(value)}"
            elif letter == "F":
                self.feed = value
            elif letter == "S":
                self.power = value
        for letter, value in words:
            if letter == "X":
                self.x, moved = (value if self.absolute else self.x + value), True
            elif letter == "Y":
                self.y, moved = (value if self.absolute else self.y + value), True
        return moved


def _on_segment(point, a, b, tolerance=ON_SEGMENT_MM):
    (px, py), (ax, ay), (bx, by) = point, a, b
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)) <= tolerance


def resume_gcode(gcode_text, acked, planner_blocks=PLANNER_BLOCKS, head=None):
    """Resume of a stopped job (alarm, stop, disconnection) after `acked` acknowledged lines: (text to send, number of
    the resume line starting at 1, number of lines of the job), or None if nothing is left.

    `head`: (x, y) position of the head when stopped, as reported by GRBL. Among the lines GRBL could have in
    memory, the resume starts from the one whose stroke goes through this point (the first one, if there are
    several) and the head goes back there: only the rest of the stroke is engraved. Without a position (None or
    NaN), or if it is on none of these strokes (G92 origin offset, relative mode), the resume restarts
    `planner_blocks` lines before the last acknowledged one: a few strokes are engraved again rather than leaving a
    gap.

    The text starts with the G-Code state at the resume point: units, absolute or relative mode, laser off during
    the G0 return, then laser command, power, motion mode and speed; the remaining lines follow.

    shortcut: G92 (origin offset) and modal G2 / G3 arcs (without a G word on the resumed line) are not restored;
    the G-Code generated here contains none, to be handled if an imported file needs it.

    Args:
        gcode_text: G-Code of the stopped job.
        acked: number of lines GRBL acknowledged.
        planner_blocks: number of moves GRBL may still have held in memory.
        head: (x, y) in mm where the head stopped, None if unknown.

    Returns:
        (text to send, resume line number from 1, total number of lines), or None if nothing is left.
    """
    lines = gcode_lines(gcode_text)
    start = max(0, acked - planner_blocks)
    if start >= len(lines):
        return None
    state = _GcodeState()
    for line in lines[:start]:
        state.apply(line)
    x, y = state.x, state.y
    if head is not None:
        probe = state.copy()
        for index in range(start, min(acked, len(lines))):
            before, (ax, ay) = probe.copy(), (probe.x, probe.y)
            if probe.apply(lines[index]) and before.absolute and _on_segment(head, (ax, ay), (probe.x, probe.y)):
                start, state, (x, y) = index, before, head
                break
    prologue = [state.units, "M5", "G90", f"G0 X{x:.3f} Y{y:.3f}"]
    if not state.absolute:
        prologue.append("G91")
    if state.laser != "M5":
        prologue.append(f"{state.laser} S{state.power:g}" if state.power is not None else state.laser)
    if state.motion in (0, 1):
        prologue.append(f"G{state.motion} F{state.feed:g}" if state.feed is not None else f"G{state.motion}")
    elif state.feed is not None:
        prologue.append(f"F{state.feed:g}")
    return "\n".join(prologue + lines[start:]), start + 1, len(lines)
