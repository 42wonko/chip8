"""XO-CHIP instruction representation for four-byte instructions."""

from dataclasses import dataclass

from chip8.isa.instruction import Instruction


@dataclass(frozen=True, slots=True)
class XOChipInstruction(Instruction):
    """Decoded XO-CHIP long instruction containing a 16-bit immediate."""

    immediate: int

    @property
    def length(self) -> int:
        """Return the encoded instruction length in bytes."""
        return 4
