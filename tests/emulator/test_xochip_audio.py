import unittest
from unittest.mock import MagicMock

from chip8.isa.instructionid import InstructionId
from chip8.isa.superchip10isa import SuperChip10InstructionSetArchitecture
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from emulator.xochipmachine import XOChipMachine


class TestXOChipAudioInstructions(unittest.TestCase):
    def setUp(self) -> None:
        self.machine = XOChipMachine(MagicMock(), MagicMock(), MagicMock())
        self.isa = XOChipInstructionSetArchitecture()
        self.machine.set_isa(self.isa)

    def test_audio_load_copies_sixteen_bytes_without_changing_i(self) -> None:
        self.machine.registers.i = 0x3456
        expected = bytes(range(16))
        for offset, value in enumerate(expected):
            self.machine.memory.write_byte(0x3456 + offset, value)
        instruction = self.isa.decode(0x200, 0xF002)

        result = self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.audio.pattern, expected)
        self.assertEqual(self.machine.registers.i, 0x3456)
        self.assertIsNone(result.memory_range)
        self.assertEqual(self.isa.format(instruction), "AUDIO")

    def test_audio_load_takes_a_copy_of_memory(self) -> None:
        self.machine.registers.i = 0x4000
        self.machine.memory.write_byte(0x4000, 0x80)
        self.isa.execute(self.machine, self.isa.decode(0x200, 0xF002))
        self.machine.memory.write_byte(0x4000, 0x00)
        self.assertEqual(self.machine.audio.pattern[0], 0x80)

    def test_audio_pitch_uses_vx(self) -> None:
        self.machine.registers.write_register(7, 0xA5)
        instruction = self.isa.decode(0x200, 0xF73A)

        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.audio.pitch, 0xA5)
        self.assertEqual(self.isa.format(instruction), "PITCH V7")

    def test_audio_instructions_are_not_decoded_by_superchip(self) -> None:
        schip = SuperChip10InstructionSetArchitecture()
        self.assertEqual(schip.decode(0x200, 0xF002).id, InstructionId.UNKNOWN)
        self.assertEqual(schip.decode(0x200, 0xF73A).id, InstructionId.UNKNOWN)

    def test_reset_restores_audio_pattern_and_pitch(self) -> None:
        self.machine.audio.load_pattern(bytes(range(16)))
        self.machine.audio.set_pitch(100)

        self.machine.reset()

        self.assertEqual(self.machine.audio.pattern, bytes(16))
        self.assertEqual(self.machine.audio.pitch, 64)


if __name__ == "__main__":
    unittest.main()
