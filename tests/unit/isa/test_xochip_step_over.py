"""XO-CHIP debugger integration tests."""

import unittest
from unittest.mock import MagicMock

from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from tests.helpers import create_controller


class TestXOChipStepOver(unittest.TestCase):
    """Verify debugger commands handle XO-CHIP long instructions."""

    def test_step_over_executes_ld_i_long_as_one_instruction(self) -> None:
        controller = create_controller()
        isa = XOChipInstructionSetArchitecture()
        controller._isa = isa
        controller._code_analysis.set_isa(isa)
        controller._machine.registers.pc = 0x0300
        for offset, value in enumerate((0xF0, 0x00, 0x12, 0x34)):
            controller._machine.memory.write_byte(0x0300 + offset, value)
        controller.step = MagicMock()

        controller.step_over()

        controller.step.assert_called_once_with()
        self.assertIsNone(controller._debugger.temporary_breakpoint)

    def test_step_over_call_keeps_two_byte_return_address(self) -> None:
        controller = create_controller()
        controller._machine.registers.pc = 0x0300
        controller._machine.memory.write_byte(0x0300, 0x23)
        controller._machine.memory.write_byte(0x0301, 0x45)
        controller.run = MagicMock()

        controller.step_over()

        controller.run.assert_called_once_with()
        self.assertEqual(controller._debugger.temporary_breakpoint, 0x0302)


if __name__ == "__main__":
    unittest.main(verbosity=2)
