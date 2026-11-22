"""XO-CHIP CPU register implementation."""

from __future__ import annotations

from emulator.chip8registers import Chip8Registers
from emulator.constants import WORD_MASK


class XOChipRegisters(Chip8Registers):
    """CHIP-8 registers with 16-bit I and PC and a 0..16 stack pointer."""

    def copy(self) -> XOChipRegisters:
        """Return a deep copy preserving the XO-CHIP register type."""
        registers = XOChipRegisters(self._diagnostics, self._logger)
        registers._v[:] = self._v[:]
        registers._i = self._i
        registers._pc = self._pc
        registers._sp = self._sp
        return registers

    @property
    def i(self) -> int:
        """Return the 16-bit index register."""
        return self._i

    @i.setter
    def i(self, value: int) -> None:
        """Set the 16-bit index register.

        @param value
            New index register value.
        """
        self._i = value & WORD_MASK

    @property
    def pc(self) -> int:
        """Return the 16-bit program counter."""
        return self._pc

    @pc.setter
    def pc(self, value: int) -> None:
        """Set the 16-bit program counter.

        @param value
            New program counter value.
        """
        self._pc = value & WORD_MASK

    @property
    def sp(self) -> int:
        """Return the stack pointer, which ranges from zero through 16."""
        return self._sp

    @sp.setter
    def sp(self, value: int) -> None:
        """Set the stack pointer.

        @param value
            New stack pointer value in the inclusive range 0..16.
        """
        if value < 0 or value > 16:
            raise ValueError("XO-CHIP stack pointer must be between 0 and 16.")
        self._sp = value
