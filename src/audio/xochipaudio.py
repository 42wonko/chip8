"""XO-CHIP programmable audio hardware state."""

from __future__ import annotations


class XOChipAudio:
    """The 16-byte XO-CHIP audio pattern buffer and pitch register."""

    PATTERN_SIZE = 16
    DEFAULT_PITCH = 64

    def __init__(self) -> None:
        self._pattern = bytes(self.PATTERN_SIZE)
        self._pitch = self.DEFAULT_PITCH

    @property
    def pattern(self) -> bytes:
        """Return an immutable snapshot of the audio pattern."""
        return self._pattern

    @property
    def pitch(self) -> int:
        """Return the current eight-bit audio pitch value."""
        return self._pitch

    def load_pattern(self, pattern: bytes) -> None:
        """Replace the pattern buffer with exactly sixteen bytes.

        @param pattern
            Audio pattern copied from emulated memory.
        """
        if len(pattern) != self.PATTERN_SIZE:
            raise ValueError("XO-CHIP audio pattern must contain exactly 16 bytes.")
        self._pattern = bytes(pattern)

    def set_pitch(self, pitch: int) -> None:
        """Set the eight-bit pattern playback pitch.

        @param pitch
            Pitch register value in the range 0 through 255.
        """
        if not 0 <= pitch <= 0xFF:
            raise ValueError("XO-CHIP pitch must be in the range 0 through 255.")
        self._pitch = pitch

    def reset(self) -> None:
        """Reset the pattern buffer and pitch register."""
        self._pattern = bytes(self.PATTERN_SIZE)
        self._pitch = self.DEFAULT_PITCH
