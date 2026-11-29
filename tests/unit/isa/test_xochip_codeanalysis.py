"""XO-CHIP code-analysis regression tests."""

import unittest

from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from controller.codeanalysis import CodeAnalysis, CodeStatus
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from controller.emulatorconfiguration import EmulatorConfiguration
from controller.logging import LogManager
from emulator.constants import PROGRAM_START
from tests.helpers import create_machine


class TestXOChipCodeAnalysis(unittest.TestCase):
    """Verify static analysis of four-byte XO-CHIP instructions."""

    def setUp(self) -> None:
        self.diagnostics = Diagnostics()
        self.log_manager = LogManager()
        self.log_manager.configure(EmulatorConfiguration())
        self.machine = create_machine()
        self.isa = XOChipInstructionSetArchitecture()
        self.analysis = CodeAnalysis(
            self.machine.memory,
            self.diagnostics.reporter(DiagnosticSource.ANALYZER),
            self.log_manager.application_logger(DiagnosticSource.ANALYZER),
            self.isa
        )

    def load_rom(self, *values: int) -> None:
        """Load test bytes at PROGRAM_START and set the analyzed ROM range."""
        for offset, value in enumerate(values):
            self.machine.memory.write_byte(PROGRAM_START + offset, value)
        self.analysis.set_rom_range(PROGRAM_START, PROGRAM_START + len(values))

    def test_linear_analysis_advances_past_four_byte_ldi(self) -> None:
        self.load_rom(
            0xF0, 0x00, 0x12, 0x34,  # LDI 0x1234
            0x00, 0xE0               # CLS
        )

        self.analysis.rebuild()

        ldi_index = self.analysis.find_row(PROGRAM_START)
        cls_index = self.analysis.find_row(PROGRAM_START + 4)
        self.assertIsNotNone(ldi_index)
        self.assertIsNotNone(cls_index)

        ldi_row = self.analysis.row(ldi_index)
        cls_row = self.analysis.row(cls_index)

        self.assertEqual(ldi_row.raw_bytes, bytes((0xF0, 0x00, 0x12, 0x34)))
        self.assertEqual(ldi_row.interpretation, "LD I, #1234")
        self.assertEqual(ldi_row.status, CodeStatus.CODE)
        self.assertEqual(cls_row.raw_bytes, bytes((0x00, 0xE0)))
        self.assertEqual(cls_row.interpretation, "CLS")
        self.assertEqual(cls_row.status, CodeStatus.CODE)
        self.assertIsNone(self.analysis.find_row(PROGRAM_START + 2))

    def test_conditional_skip_skips_complete_four_byte_ldi(self) -> None:
        self.load_rom(
            0x30, 0x00,              # SE V0, 00
            0xF0, 0x00, 0xAB, 0xCD,  # LDI 0xABCD
            0x00, 0xE0               # CLS
        )

        self.analysis.rebuild()

        skip_index = self.analysis.find_row(PROGRAM_START)
        ldi_index = self.analysis.find_row(PROGRAM_START + 2)
        cls_index = self.analysis.find_row(PROGRAM_START + 6)
        self.assertIsNotNone(skip_index)
        self.assertIsNotNone(ldi_index)
        self.assertIsNotNone(cls_index)

        skip_row = self.analysis.row(skip_index)
        ldi_row = self.analysis.row(ldi_index)
        cls_row = self.analysis.row(cls_index)

        self.assertEqual(skip_row.interpretation, "SE V0, 00")
        self.assertEqual(ldi_row.raw_bytes, bytes((0xF0, 0x00, 0xAB, 0xCD)))
        self.assertEqual(cls_row.interpretation, "CLS")
        self.assertEqual(cls_row.status, CodeStatus.CODE)
        self.assertIsNone(self.analysis.find_row(PROGRAM_START + 4))


if __name__ == "__main__":
    unittest.main(verbosity=2)
