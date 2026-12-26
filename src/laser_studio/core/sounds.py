"""Sounds of the application, made on the fly: a soft chime note (quick attack, gradual fade, slight octave harmonic)
rather than a shrill beep. No file shipped, no dependency: the sound is played by the system (winsound on Windows,
pw-play / paplay / aplay on Linux, afplay on macOS).

    play(TICK)          # "tick" of the countdown before engraving
    play(GO)            # the engraving starts
    if not play(TICK):  # no audio player: up to the caller to make a system beep
        ...
"""
import io
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

RATE = 44100
# Lecteurs audio essayés dans l'ordre (Linux : PipeWire, PulseAudio, ALSA ; macOS).
PLAYERS = (("pw-play",), ("paplay",), ("aplay", "-q"), ("afplay",))


def chime(notes, duration, volume=0.35):
    """WAV (bytes, 16 bit mono): the `notes` frequencies (Hz) played together during `duration` seconds, 5 ms attack
    (no click) then exponential fade, each note with its octave at 25 %.

    Args:
        notes: frequencies in Hz.
        duration: in seconds.
        volume: from 0 to 1.

    Returns:
        The content of the WAV file.
    """
    frames = bytearray()
    for i in range(int(RATE * duration)):
        t = i / RATE
        envelope = min(1.0, t / 0.005) * math.exp(-5.0 * t / duration)
        sample = sum(math.sin(2 * math.pi * f * t) + 0.25 * math.sin(4 * math.pi * f * t) for f in notes)
        frames += struct.pack("<h", int(32767 * volume * envelope * sample / (1.25 * len(notes))))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(bytes(frames))
    return buffer.getvalue()


TICK = "tick"       # La 5, court : une seconde de moins
GO = "go"           # Mi 5 + Si 5 (une quinte), plus long : la gravure démarre
SOUNDS = {TICK: lambda: chime((880.0,), 0.18), GO: lambda: chime((659.25, 987.77), 0.7)}


def sound_file(name):
    """WAV file of the sound `name`, written once in the temporary folder (players read a file).

    Args:
        name: key of `SOUNDS`.

    Returns:
        The path of the file.
    """
    path = os.path.join(tempfile.gettempdir(), f"laser-studio-pro-{name}.wav")
    if not os.path.isfile(path):
        with open(path, "wb") as f:
            f.write(SOUNDS[name]())
    return path


def play(name):
    """Play the sound `name` without waiting for the end. False if no audio player is available or if playback fails
    (the sound is only a comfort: never an exception).

    Args:
        name: key of `SOUNDS`.

    Returns:
        True if playback was started.
    """
    try:
        path = sound_file(name)
        if sys.platform == "win32":
            import winsound      # module standard, Windows seulement
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return True
        for player in PLAYERS:
            if shutil.which(player[0]):
                subprocess.Popen([*player, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
    except (OSError, RuntimeError):
        pass
    return False
