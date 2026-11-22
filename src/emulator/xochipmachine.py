"""XO-CHIP virtual machine hardware composition."""

from chip8.isa.instruction import Instruction
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from emulator.chip8framebuffer import Chip8Framebuffer
from emulator.chip8machine import Chip8Machine
from emulator.chip8memory import Chip8Memory
from emulator.chip8registers import Chip8Registers
from emulator.chip8stack import Chip8Stack
from emulator.xochipaudio import XOChipAudio
from emulator.xochipframebuffer import XOChipFramebuffer
from emulator.xochipmemory import XOChipMemory
from emulator.xochipregisters import XOChipRegisters
from emulator.xochipstack import XOChipStack


class XOChipMachine(Chip8Machine):
    """CHIP-8 machine configured with XO-CHIP memory and CPU registers."""

    def _create_memory(self) -> Chip8Memory:
        """Create 64 KiB XO-CHIP memory."""
        return XOChipMemory(self._diagnostics, self._logger)

    def _create_registers(self) -> Chip8Registers:
        """Create XO-CHIP CPU registers."""
        return XOChipRegisters(self._diagnostics, self._logger)

    def _create_stack(self, registers: Chip8Registers) -> Chip8Stack:
        """Create the 16-entry XO-CHIP call stack.

        @param registers
            XO-CHIP register set associated with the stack.
        """
        return XOChipStack(self._diagnostics, self._logger, registers)

    def fetch_instruction(self) -> Instruction:
        """Fetch and decode the next two-byte or four-byte XO-CHIP instruction."""
        address = self._registers.pc
        opcode = (self._memory.read_byte(address) << 8) | self._memory.read_byte(address + 1)
        if opcode == 0xF000:
            immediate = (self._memory.read_byte(address + 2) << 8) | self._memory.read_byte(address + 3)
            isa = self._require_xochip_isa()
            self._registers.pc += 4
            return isa.decode_long(address, immediate)
        isa = self._require_xochip_isa()
        self._registers.pc += 2
        return isa.decode(address, opcode)


    def peek_instruction(self) -> Instruction:
        """Decode the next instruction without changing the program counter."""
        address = self._registers.pc
        opcode = (self._memory.read_byte(address) << 8) | self._memory.read_byte(address + 1)
        if opcode == 0xF000:
            immediate = (self._memory.read_byte(address + 2) << 8) | self._memory.read_byte(address + 3)
            return self._require_xochip_isa().decode_long(address, immediate)
        return self._require_xochip_isa().decode(address, opcode)


    def _require_xochip_isa(self) -> XOChipInstructionSetArchitecture:
        """Return the configured XO-CHIP ISA or raise a configuration error."""
        isa = self.isa
        if not isinstance(isa, XOChipInstructionSetArchitecture):
            raise RuntimeError("XOChipMachine requires XOChipInstructionSetArchitecture.")
        return isa


    def _create_framebuffer(self) -> Chip8Framebuffer:
        """Create the XO-CHIP two-plane framebuffer.

        @return
            XO-CHIP framebuffer instance.
        """
        return XOChipFramebuffer(self._diagnostics, self._logger)


    def _create_audio(self) -> XOChipAudio:
        """Create XO-CHIP programmable audio hardware."""
        return XOChipAudio()


