"""XO-CHIP call stack implementation."""

from chip8.exceptions import CallStackOverflowError, CallStackUnderflowError
from emulator.chip8stack import Chip8Stack
from emulator.constants import STACK_SIZE, WORD_MASK


class XOChipStack(Chip8Stack):
    """Sixteen-entry stack storing full 16-bit return addresses."""

    def push(self, address: int) -> None:
        """Push a 16-bit return address.

        @param address
            Return address to store.

        @raises CallStackOverflowError
            If all sixteen stack entries are occupied.
        """
        if self._registers.sp >= STACK_SIZE:
            self._logger.error("XO-CHIP stack overflow.")
            self._diagnostics.error("XO-CHIP stack overflow.")
            raise CallStackOverflowError("XO-CHIP stack overflow.")

        self._stack[self._registers.sp] = address & WORD_MASK
        self._registers.sp += 1

    def pop(self) -> int:
        """Pop a 16-bit return address.

        @return
            Return address from the top of the stack.

        @raises CallStackUnderflowError
            If the stack is empty.
        """
        if self._registers.sp == 0:
            self._logger.error("XO-CHIP stack underflow.")
            self._diagnostics.error("XO-CHIP stack underflow.")
            raise CallStackUnderflowError("XO-CHIP stack underflow.")

        self._registers.sp -= 1
        return self._stack[self._registers.sp]
