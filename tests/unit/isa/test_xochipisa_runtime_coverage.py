"""Additional runtime and defensive-path coverage for the XO-CHIP ISA."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from chip8.isa.instruction import Instruction
from chip8.isa.instructionid import InstructionId
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from chip8.isa.xochipinstruction import XOChipInstruction
from emulator.xochipmachine import XOChipMachine


class TestXOChipISARuntimeCoverage(unittest.TestCase):
    def setUp(self) -> None:
        self.machine = XOChipMachine(MagicMock(), MagicMock(), MagicMock())
        self.isa = XOChipInstructionSetArchitecture()
        self.machine.set_isa(self.isa)

    def _set_skip_target(self, opcode: int) -> None:
        self.machine.registers.pc = 0x300
        self.machine.memory.write_byte(0x300, opcode >> 8)
        self.machine.memory.write_byte(0x301, opcode & 0xFF)

    def test_two_byte_decode_rejects_long_load_opcode(self) -> None:
        with self.assertRaises(ValueError):
            self.isa.decode(0x200, 0xF000)

    def test_se_register_rejects_nonzero_low_nibble(self) -> None:
        instruction = Instruction(
            address=0x200,
            opcode=0x5121,
            id=InstructionId.SE_REGISTER,
            x=1,
            y=2,
            n=1,
            nn=0x21,
            nnn=0x121
        )

        with self.assertRaises(NotImplementedError):
            self.isa._execute_se_register(self.machine, instruction)

    def test_se_register_does_not_skip_when_registers_differ(self) -> None:
        self.machine.registers.write_register(1, 0x11)
        self.machine.registers.write_register(2, 0x22)
        self._set_skip_target(0x6001)

        self.isa.execute(self.machine, self.isa.decode(0x200, 0x5120))

        self.assertEqual(self.machine.registers.pc, 0x300)

    def test_sne_register_does_not_skip_when_registers_match(self) -> None:
        self.machine.registers.write_register(1, 0x33)
        self.machine.registers.write_register(2, 0x33)
        self._set_skip_target(0x6001)

        self.isa.execute(self.machine, self.isa.decode(0x200, 0x9120))

        self.assertEqual(self.machine.registers.pc, 0x300)

    def test_skp_does_not_skip_when_key_is_not_pressed(self) -> None:
        self.machine.registers.write_register(1, 5)
        self._set_skip_target(0x6001)

        self.isa.execute(self.machine, self.isa.decode(0x200, 0xE19E))

        self.assertEqual(self.machine.registers.pc, 0x300)

    def test_sknp_does_not_skip_when_key_is_pressed(self) -> None:
        self.machine.registers.write_register(1, 5)
        self.machine.keyboard.press(5)
        self._set_skip_target(0x6001)

        self.isa.execute(self.machine, self.isa.decode(0x200, 0xE1A1))

        self.assertEqual(self.machine.registers.pc, 0x300)

    def test_conditional_skip_advances_over_four_byte_instruction(self) -> None:
        self.machine.registers.write_register(1, 0x44)
        self._set_skip_target(0xF000)
        self.machine.memory.write_byte(0x302, 0x12)
        self.machine.memory.write_byte(0x303, 0x34)

        self.isa.execute(self.machine, self.isa.decode(0x200, 0x3144))

        self.assertEqual(self.machine.registers.pc, 0x304)

    def test_long_load_execution_rejects_base_instruction(self) -> None:
        instruction = Instruction(
            address=0x200,
            opcode=0xF000,
            id=InstructionId.LD_I_LONG,
            x=0,
            y=0,
            n=0,
            nn=0,
            nnn=0
        )

        with self.assertRaises(TypeError):
            self.isa._execute_ld_i_long(self.machine, instruction)

    def test_long_load_formatter_rejects_base_instruction(self) -> None:
        instruction = Instruction(
            address=0x200,
            opcode=0xF000,
            id=InstructionId.LD_I_LONG,
            x=0,
            y=0,
            n=0,
            nn=0,
            nnn=0
        )

        with self.assertRaises(TypeError):
            self.isa.format(instruction)

    def test_display_type_guard_rejects_classic_framebuffer(self) -> None:
        machine = SimpleNamespace(framebuffer=MagicMock())

        with self.assertRaises(TypeError):
            self.isa._get_xochip_framebuffer(machine)

    def test_audio_type_guard_rejects_non_xochip_audio(self) -> None:
        machine = SimpleNamespace(audio=MagicMock())

        with self.assertRaises(TypeError):
            self.isa._get_xochip_audio(machine)

    def test_xochip_scroll_and_plane_instructions_have_specific_formatting(self) -> None:
        self.assertEqual(self.isa.format(self.isa.decode(0x200, 0x00D3)), "SCU 3")
        self.assertEqual(self.isa.format(self.isa.decode(0x202, 0xF201)), "PLANE 2")

    def test_long_decode_returns_xochip_instruction(self) -> None:
        instruction = self.isa.decode_long(0x2345, 0xABCD)

        self.assertIsInstance(instruction, XOChipInstruction)
        self.assertEqual(instruction.immediate, 0xABCD)


if __name__ == "__main__":
    unittest.main()
