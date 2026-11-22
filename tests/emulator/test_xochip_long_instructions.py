import unittest
from unittest.mock import MagicMock

from chip8.isa.classicisa import ClassicInstructionSetArchitecture
from chip8.isa.instruction import Instruction
from chip8.isa.instructionid import InstructionId
from chip8.isa.xochipinstruction import XOChipInstruction
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from emulator.chip8machine import Chip8Machine
from emulator.xochipmachine import XOChipMachine


class TestXOChipLongInstruction(unittest.TestCase):
    def setUp(self) -> None:
        self.machine = XOChipMachine(MagicMock(), MagicMock(), MagicMock())
        self.isa = XOChipInstructionSetArchitecture()
        self.machine.set_isa(self.isa)

    def write_word(self, address: int, value: int) -> None:
        self.machine.memory.write_byte(address, (value >> 8) & 0xFF)
        self.machine.memory.write_byte(address + 1, value & 0xFF)

    def test_fetch_long_instruction_reads_immediate_and_advances_four_bytes(self) -> None:
        self.machine.registers.pc = 0x2345
        self.write_word(0x2345, 0xF000)
        self.write_word(0x2347, 0xABCD)

        instruction = self.machine.fetch_instruction()

        self.assertIsInstance(instruction, XOChipInstruction)
        assert isinstance(instruction, XOChipInstruction)
        self.assertEqual(instruction.id, InstructionId.LD_I_LONG)
        self.assertEqual(instruction.address, 0x2345)
        self.assertEqual(instruction.opcode, 0xF000)
        self.assertEqual(instruction.immediate, 0xABCD)
        self.assertEqual(instruction.length, 4)
        self.assertEqual(self.machine.registers.pc, 0x2349)

    def test_peek_long_instruction_does_not_advance_program_counter(self) -> None:
        self.machine.registers.pc = 0x2345
        self.write_word(0x2345, 0xF000)
        self.write_word(0x2347, 0xABCD)

        instruction = self.machine.peek_instruction()

        self.assertIsInstance(instruction, XOChipInstruction)
        assert isinstance(instruction, XOChipInstruction)
        self.assertEqual(instruction.immediate, 0xABCD)
        self.assertEqual(self.machine.registers.pc, 0x2345)

    def test_two_byte_instruction_at_high_address_keeps_full_address(self) -> None:
        self.machine.registers.pc = 0x2345
        self.write_word(0x2345, 0x600A)

        instruction = self.machine.fetch_instruction()

        self.assertIsInstance(instruction, Instruction)
        self.assertEqual(instruction.address, 0x2345)
        self.assertEqual(instruction.id, InstructionId.LD_BYTE)
        self.assertEqual(self.machine.registers.pc, 0x2347)

    def test_long_instruction_can_end_at_top_of_memory(self) -> None:
        self.machine.registers.pc = 0xFFFC
        self.write_word(0xFFFC, 0xF000)
        self.write_word(0xFFFE, 0x1234)

        instruction = self.machine.fetch_instruction()

        self.assertIsInstance(instruction, XOChipInstruction)
        assert isinstance(instruction, XOChipInstruction)
        self.assertEqual(instruction.immediate, 0x1234)
        self.assertEqual(self.machine.registers.pc, 0x0000)

    def test_truncated_long_instruction_does_not_advance_program_counter(self) -> None:
        self.machine.registers.pc = 0xFFFD
        self.write_word(0xFFFD, 0xF000)

        with self.assertRaises(IndexError):
            self.machine.fetch_instruction()

        self.assertEqual(self.machine.registers.pc, 0xFFFD)

    def test_skip_instructions_skip_four_byte_long_instruction(self) -> None:
        cases = (
            (0x3000, 0, 0, False),
            (0x4001, 0, 0, False),
            (0x5010, 0, 0, False),
            (0x9010, 0, 1, False),
            (0xE09E, 5, 0, True),
            (0xE0A1, 5, 0, False)
        )

        for opcode, vx, vy, press_key in cases:
            with self.subTest(opcode=f"{opcode:04X}"):
                self.machine.reset()
                self.machine.set_isa(self.isa)
                self.machine.registers.pc = 0x202
                self.machine.registers.write_register(0, vx)
                self.machine.registers.write_register(1, vy)
                self.machine.keyboard.reset()
                if press_key:
                    self.machine.keyboard.press(vx)
                self.write_word(0x202, 0xF000)
                self.write_word(0x204, 0x1234)

                instruction = self.isa.decode(0x200, opcode)
                self.isa.execute(self.machine, instruction)

                self.assertEqual(self.machine.registers.pc, 0x206)

    def test_taken_skip_over_two_byte_instruction_advances_two_bytes(self) -> None:
        self.machine.registers.pc = 0x202
        self.machine.registers.write_register(0, 0)
        self.write_word(0x202, 0x6001)

        instruction = self.isa.decode(0x200, 0x3000)
        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.registers.pc, 0x204)

    def test_untaken_skip_does_not_advance_program_counter(self) -> None:
        self.machine.registers.pc = 0x202
        self.machine.registers.write_register(0, 1)
        self.write_word(0x202, 0xF000)

        instruction = self.isa.decode(0x200, 0x3000)
        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.registers.pc, 0x202)


class TestExistingMachineInstructionLength(unittest.TestCase):
    def test_classic_machine_still_fetches_two_byte_instructions(self) -> None:
        machine = Chip8Machine(MagicMock(), MagicMock(), MagicMock())
        machine.set_isa(ClassicInstructionSetArchitecture())
        machine.registers.pc = 0x200
        machine.memory.write_byte(0x200, 0x60)
        machine.memory.write_byte(0x201, 0x0A)

        instruction = machine.fetch_instruction()

        self.assertEqual(instruction.id, InstructionId.LD_BYTE)
        self.assertEqual(machine.registers.pc, 0x202)


if __name__ == "__main__":
    unittest.main()
