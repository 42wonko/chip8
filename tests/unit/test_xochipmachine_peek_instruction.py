"""Focused coverage tests for XOChipMachine.peek_instruction()."""

import unittest

from chip8.isa.classicisa import ClassicInstructionSetArchitecture
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from controller.logging import LogManager
from emulator.xochipmachine import XOChipMachine


class TestXOChipMachinePeekInstruction(unittest.TestCase):
    """Tests the remaining uncovered paths in XOChipMachine."""

    def setUp(self) -> None:
        """Create an XO-CHIP machine with its normal hardware composition."""
        log_manager = LogManager()
        diagnostics = Diagnostics()
        self.machine = XOChipMachine(
            diagnostics.reporter(DiagnosticSource.UNIT_TEST),
            log_manager.application_logger(DiagnosticSource.UNIT_TEST),
            log_manager.execution_trace_reporter()
        )
        self.machine.set_isa(XOChipInstructionSetArchitecture())

    def test_peek_instruction_decodes_a_two_byte_instruction(self) -> None:
        """Verify ordinary instructions use the normal ISA decoder."""
        self.machine.memory.write_byte(0x200, 0x60)
        self.machine.memory.write_byte(0x201, 0x01)

        instruction = self.machine.peek_instruction()

        self.assertEqual(instruction.address, 0x200)
        self.assertEqual(instruction.opcode, 0x6001)
        self.assertEqual(self.machine.registers.pc, 0x200)

    def test_peek_instruction_rejects_a_non_xochip_isa(self) -> None:
        """Verify the XO-CHIP machine rejects an incompatible ISA."""
        self.machine.set_isa(ClassicInstructionSetArchitecture())

        with self.assertRaises(RuntimeError):
            self.machine.peek_instruction()


if __name__ == "__main__":
    unittest.main()

