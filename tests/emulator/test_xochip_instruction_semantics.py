import unittest
from unittest.mock import MagicMock

from chip8.isa.instructionid import InstructionId
from chip8.isa.superchip10isa import SuperChip10InstructionSetArchitecture
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from emulator.xochipmachine import XOChipMachine


class TestXOChipInstructionSemantics(unittest.TestCase):
    def setUp(self) -> None:
        self.machine = XOChipMachine(MagicMock(), MagicMock(), MagicMock())
        self.isa = XOChipInstructionSetArchitecture()
        self.machine.set_isa(self.isa)

    def test_long_load_sets_full_sixteen_bit_index_register(self) -> None:
        instruction = self.isa.decode_long(0x2345, 0xABCD)

        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.registers.i, 0xABCD)

    def test_long_load_format_and_analysis_use_four_byte_length(self) -> None:
        instruction = self.isa.decode_long(0x2345, 0xABCD)

        self.assertEqual(self.isa.format(instruction), "LD I, #ABCD")
        self.assertEqual(self.isa.analyze(instruction).targets, (0x2349,))

    def test_store_register_range_ascending_preserves_index(self) -> None:
        self.machine.registers.i = 0x3456
        for register, value in enumerate((0x10, 0x20, 0x30, 0x40)):
            self.machine.registers.write_register(register, value)
        instruction = self.isa.decode(0x200, 0x5012)

        result = self.isa.execute(self.machine, instruction)

        self.assertEqual(
            [self.machine.memory.read_byte(0x3456 + offset) for offset in range(2)],
            [0x10, 0x20]
        )
        self.assertEqual(self.machine.registers.i, 0x3456)
        self.assertEqual(result.memory_range, (0x3456, 0x3457))
        self.assertEqual(self.isa.format(instruction), "SAVE V0-V1")

    def test_store_register_range_descending_preserves_order(self) -> None:
        self.machine.registers.i = 0x4000
        for register, value in enumerate((0x10, 0x20, 0x30, 0x40)):
            self.machine.registers.write_register(register, value)
        instruction = self.isa.decode(0x200, 0x5312)

        self.isa.execute(self.machine, instruction)

        self.assertEqual(
            [self.machine.memory.read_byte(0x4000 + offset) for offset in range(3)],
            [0x40, 0x30, 0x20]
        )
        self.assertEqual(self.machine.registers.i, 0x4000)

    def test_load_register_range_ascending(self) -> None:
        self.machine.registers.i = 0x5000
        self.machine.memory.write_byte(0x5000, 0xAA)
        self.machine.memory.write_byte(0x5001, 0xBB)
        instruction = self.isa.decode(0x200, 0x5013)

        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.registers[0], 0xAA)
        self.assertEqual(self.machine.registers[1], 0xBB)
        self.assertEqual(self.machine.registers.i, 0x5000)
        self.assertEqual(self.isa.format(instruction), "LOAD V0-V1")

    def test_load_register_range_descending(self) -> None:
        self.machine.registers.i = 0x5100
        self.machine.memory.write_byte(0x5100, 0xAA)
        self.machine.memory.write_byte(0x5101, 0xBB)
        self.machine.memory.write_byte(0x5102, 0xCC)
        instruction = self.isa.decode(0x200, 0x5313)

        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.registers[3], 0xAA)
        self.assertEqual(self.machine.registers[2], 0xBB)
        self.assertEqual(self.machine.registers[1], 0xCC)
        self.assertEqual(self.machine.registers.i, 0x5100)

    def test_xochip_user_flags_support_all_sixteen_registers(self) -> None:
        for register in range(16):
            self.machine.registers.write_register(register, register * 11)
        save = self.isa.decode(0x200, 0xFF75)

        self.isa.execute(self.machine, save)

        self.assertEqual(list(self.machine.user_flags), [register * 11 for register in range(16)])
        for register in range(16):
            self.machine.registers.write_register(register, 0)
        restore = self.isa.decode(0x202, 0xFF85)

        self.isa.execute(self.machine, restore)

        self.assertEqual(
            [self.machine.registers[register] for register in range(16)],
            [register * 11 for register in range(16)]
        )

    def test_xochip_user_flag_instructions_accept_all_register_indices(self) -> None:
        self.assertEqual(self.isa.decode(0x200, 0xF775).id, InstructionId.LD_R_VX)
        self.assertEqual(self.isa.decode(0x200, 0xF785).id, InstructionId.LD_VX_R)
        self.assertEqual(self.isa.decode(0x200, 0xF875).id, InstructionId.LD_R_VX)
        self.assertEqual(self.isa.decode(0x200, 0xF885).id, InstructionId.LD_VX_R)

    def test_register_range_instructions_are_xochip_specific(self) -> None:
        self.assertEqual(self.isa.decode(0x200, 0x5120).id, InstructionId.SE_REGISTER)
        self.assertEqual(self.isa.decode(0x200, 0x5122).id, InstructionId.LD_I_VX_RANGE)
        self.assertEqual(self.isa.decode(0x200, 0x5123).id, InstructionId.LD_VX_RANGE_I)
        self.assertEqual(SuperChip10InstructionSetArchitecture().decode(0x200, 0x5122).id, InstructionId.UNKNOWN)
        self.assertEqual(SuperChip10InstructionSetArchitecture().decode(0x200, 0x5123).id, InstructionId.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
