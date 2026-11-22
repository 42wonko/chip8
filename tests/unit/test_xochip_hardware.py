"""Unit tests for the XO-CHIP hardware components."""

import unittest
from unittest.mock import Mock

from chip8.exceptions import CallStackOverflowError, CallStackUnderflowError
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from emulator.chip8memory import Chip8Memory
from emulator.chip8registers import Chip8Registers
from emulator.chip8stack import Chip8Stack
from emulator.constants import ADDRESS_MASK, MEMORY_SIZE, PROGRAM_START, STACK_SIZE
from emulator.xochipmachine import XOChipMachine
from emulator.xochipmemory import XOChipMemory
from emulator.xochipregisters import XOChipRegisters
from emulator.xochipstack import XOChipStack


class XOChipHardwareTestCase(unittest.TestCase):
    """Common test support for XO-CHIP hardware tests."""

    def setUp(self) -> None:
        self.diagnostics = Diagnostics()
        self.reporter = self.diagnostics.reporter(DiagnosticSource.UNIT_TEST)
        self.logger = Mock()


class TestClassicHardwareUnchanged(XOChipHardwareTestCase):
    def test_classic_memory_remains_4_kib(self) -> None:
        memory = Chip8Memory(self.reporter, self.logger)
        self.assertEqual(memory.size(), MEMORY_SIZE)
        self.assertEqual(len(memory), MEMORY_SIZE)

    def test_classic_register_addresses_remain_12_bit(self) -> None:
        registers = Chip8Registers(self.reporter, self.logger)
        registers.i = 0x1234
        registers.pc = 0x2345
        self.assertEqual(registers.i, 0x234)
        self.assertEqual(registers.pc, 0x345)

    def test_classic_stack_keeps_existing_wrap_and_address_masking(self) -> None:
        registers = Chip8Registers(self.reporter, self.logger)
        stack = Chip8Stack(self.reporter, self.logger, registers)
        stack.push(0xFFFF)
        self.assertEqual(stack.pop(), ADDRESS_MASK)
        stack.pop()
        self.assertEqual(registers.sp, STACK_SIZE - 1)


class TestXOChipMemory(XOChipHardwareTestCase):
    def test_memory_has_64_kib(self) -> None:
        memory = XOChipMemory(self.reporter, self.logger)
        self.assertEqual(memory.size(), 0x10000)
        self.assertEqual(len(memory), 0x10000)

    def test_high_memory_address_can_be_read_and_written(self) -> None:
        memory = XOChipMemory(self.reporter, self.logger)
        memory.write_byte(0xFFFF, 0xA5)
        self.assertEqual(memory.read_byte(0xFFFF), 0xA5)

    def test_address_after_memory_is_rejected(self) -> None:
        memory = XOChipMemory(self.reporter, self.logger)
        with self.assertRaises(IndexError):
            memory.read_byte(0x10000)

    def test_reset_clears_all_64_kib(self) -> None:
        memory = XOChipMemory(self.reporter, self.logger)
        memory.write_byte(0xFFFF, 0xA5)
        memory.reset()
        self.assertEqual(memory.read_byte(0xFFFF), 0)

    def test_rom_can_fill_remaining_memory(self) -> None:
        memory = XOChipMemory(self.reporter, self.logger)
        rom = bytes(memory.size() - PROGRAM_START)
        memory.load_rom(rom)
        self.assertEqual(memory.read_byte(0xFFFF), 0)

    def test_rom_larger_than_remaining_memory_is_rejected(self) -> None:
        memory = XOChipMemory(self.reporter, self.logger)
        rom = bytes(memory.size() - PROGRAM_START + 1)
        with self.assertRaises(ValueError):
            memory.load_rom(rom)


class TestXOChipRegisters(XOChipHardwareTestCase):
    def test_index_and_program_counter_are_16_bit(self) -> None:
        registers = XOChipRegisters(self.reporter, self.logger)
        registers.i = 0xABCD
        registers.pc = 0xFEDC
        self.assertEqual(registers.i, 0xABCD)
        self.assertEqual(registers.pc, 0xFEDC)

    def test_index_and_program_counter_wrap_at_16_bits(self) -> None:
        registers = XOChipRegisters(self.reporter, self.logger)
        registers.i = 0x10000
        registers.pc = 0x10001
        self.assertEqual(registers.i, 0)
        self.assertEqual(registers.pc, 1)

    def test_general_registers_remain_8_bit(self) -> None:
        registers = XOChipRegisters(self.reporter, self.logger)
        registers[0] = 0x123
        self.assertEqual(registers[0], 0x23)

    def test_stack_pointer_can_represent_full_stack(self) -> None:
        registers = XOChipRegisters(self.reporter, self.logger)
        registers.sp = STACK_SIZE
        self.assertEqual(registers.sp, STACK_SIZE)

    def test_stack_pointer_rejects_values_outside_range(self) -> None:
        registers = XOChipRegisters(self.reporter, self.logger)
        with self.assertRaises(ValueError):
            registers.sp = STACK_SIZE + 1
        with self.assertRaises(ValueError):
            registers.sp = -1

    def test_copy_preserves_xochip_register_type_and_values(self) -> None:
        registers = XOChipRegisters(self.reporter, self.logger)
        registers.i = 0xABCD
        registers.pc = 0xFEDC
        registers.sp = STACK_SIZE
        registers[3] = 0xA5
        copied = registers.copy()
        self.assertIsInstance(copied, XOChipRegisters)
        self.assertEqual(copied.i, 0xABCD)
        self.assertEqual(copied.pc, 0xFEDC)
        self.assertEqual(copied.sp, STACK_SIZE)
        self.assertEqual(copied[3], 0xA5)
        copied[3] = 0x12
        self.assertEqual(registers[3], 0xA5)


class TestXOChipStack(XOChipHardwareTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.registers = XOChipRegisters(self.reporter, self.logger)
        self.stack = XOChipStack(self.reporter, self.logger, self.registers)

    def test_stack_stores_16_bit_return_addresses(self) -> None:
        self.stack.push(0xABCD)
        self.assertEqual(self.stack.pop(), 0xABCD)

    def test_stack_accepts_sixteen_entries(self) -> None:
        for address in range(STACK_SIZE):
            self.stack.push(0xF000 + address)
        self.assertEqual(self.stack.size(), STACK_SIZE)
        self.assertEqual(self.stack.peek(), 0xF000 + STACK_SIZE - 1)

    def test_stack_overflow_is_rejected(self) -> None:
        for address in range(STACK_SIZE):
            self.stack.push(address)
        with self.assertRaises(CallStackOverflowError):
            self.stack.push(0x1234)
        self.assertEqual(self.stack.size(), STACK_SIZE)

    def test_stack_underflow_is_rejected(self) -> None:
        with self.assertRaises(CallStackUnderflowError):
            self.stack.pop()
        self.assertEqual(self.stack.size(), 0)

    def test_reset_clears_full_stack(self) -> None:
        for address in range(STACK_SIZE):
            self.stack.push(address + 1)
        self.stack.reset()
        self.assertTrue(self.stack.empty())
        self.assertEqual(self.registers.sp, 0)


class TestXOChipMachine(XOChipHardwareTestCase):
    def test_machine_uses_xochip_hardware_components(self) -> None:
        machine = XOChipMachine(self.reporter, self.logger, Mock())
        self.assertIsInstance(machine.memory, XOChipMemory)
        self.assertIsInstance(machine.registers, XOChipRegisters)
        self.assertIsInstance(machine.stack, XOChipStack)
        self.assertIs(machine.stack.registers, machine.registers)
        self.assertEqual(machine.memory.size(), 0x10000)
        self.assertEqual(machine.registers.pc, PROGRAM_START)


if __name__ == "__main__":
    unittest.main(verbosity=2)
