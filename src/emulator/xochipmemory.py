"""XO-CHIP memory implementation."""

from emulator.chip8memory import Chip8Memory


class XOChipMemory(Chip8Memory):
    """64 KiB memory used by XO-CHIP."""

    MEMORY_CAPACITY: int = 0x10000
