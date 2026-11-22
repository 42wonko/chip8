"""
@file chip8memory.py

@brief CHIP-8 memory implementation.

@details
Implements the 4096-byte memory of the CHIP-8 virtual machine.

The class provides safe access to memory through methods for reading
and writing bytes and words, loading ROM images, and clearing memory.

Memory addresses are validated according to the CHIP-8 specification.
Negative addresses and accesses beyond the end of memory are rejected.

@author
Michael Dlubatz

@copyright
MIT License
"""

from __future__ import annotations

from controller.applicationlogreporter import ApplicationLogReporter
from controller.diagnostics import DiagnosticReporter
from emulator.constants import MEMORY_SIZE, PROGRAM_START


class Chip8Memory:
    """
    @brief CHIP-8 main memory.
    """

    MEMORY_CAPACITY: int = MEMORY_SIZE

    def __init__(self, diagnostics: DiagnosticReporter, logger: ApplicationLogReporter) -> None:
        """
        @brief Construct an empty memory.
        """
        self._diagnostics = diagnostics
        self._logger = logger
        self._memory: bytearray = bytearray(self.MEMORY_CAPACITY)


    ###########################################################################
    # Public interface
    ###########################################################################
    def reset(self) -> None:
        """
        @brief Reset and clear the complete memory.
        """
        self._logger.info("Clearing emulator memory.")
        self._memory[:] = b"\x00" * self.MEMORY_CAPACITY


    def read_byte(self, address: int) -> int:
        """
        @brief Read a single byte.

        @param address
            Memory address.

        @return
            Byte stored at the specified address.
        """
        self._validate_address(address)
        return self._memory[address]


    def write_byte(self, address: int, value: int) -> None:
        """
        @brief Write a single byte.

        @param address
            Memory address.

        @param value
            Byte value.
        """
        self._validate_address(address)
        self._memory[address] = value


    def load_rom(self, data: bytes) -> None:
        """
        @brief Load a ROM image.

        @param data
            ROM contents.
        """
        end: int = PROGRAM_START + len(data)
        if end > self.MEMORY_CAPACITY:
            self._logger.error( f"ROM size {len(data)} exceeds maximum {self.MEMORY_CAPACITY} bytes.")
            self._diagnostics.error( f"ROM is too large ({len(data)} bytes).")
            raise ValueError("ROM image exceeds available memory.")
        self._logger.info( f"Copied {len(data)} ROM bytes to memory at 0x{PROGRAM_START:03X}.")
        self._memory[PROGRAM_START:end] = data


    def size(self) -> int:
        """
        @brief Return memory size.

        @return
            Memory size in bytes.
        """
        return self.MEMORY_CAPACITY


    ###########################################################################
    # Python convenience methods
    ###########################################################################
    def __len__(self) -> int:
        """
        @brief Return the memory size.

        @return
            Memory size.
        """
        return self.MEMORY_CAPACITY

    def __getitem__(self, address: int) -> int:
        """
        @brief Read a byte using index notation.

        @param address
            Memory address.

        @return
            Byte stored at the specified address.
        """
        return self.read_byte(address)

    ###########################################################################
    # Private helpers
    ###########################################################################
    def _validate_address(self, address: int, length: int = 1) -> None:
        """
        @brief Validate a memory access.

        @param address
            Start address.

        @param length
            Number of bytes to access.

        @exception IndexError
            Address outside valid memory.
        """

        if address < 0:
            raise IndexError( f"Memory address 0x{address:X} is out of range.")

        if address + length > self.MEMORY_CAPACITY:
            raise IndexError( f"Memory address 0x{address:03X} is out of range.")
