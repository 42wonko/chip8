"""Tests for the final reachable memory-model and code-analysis branches."""

from __future__ import annotations

import unittest

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from chip8.isa.schipcisa import SCHIPCInstructionSetArchitecture
from controller.codeanalysis import CodeAnalysis, CodeStatus
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from controller.emulatorconfiguration import EmulatorConfiguration
from controller.logging import LogManager
from emulator.constants import PROGRAM_START
from gui.memorytablemodel import MemoryTableModel
from tests.helpers import create_machine


class TestMemoryTableModelNonBackgroundRole(unittest.TestCase):
    """Cover the false outcome of the BackgroundRole condition."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._application = QApplication.instance()
        if cls._application is None:
            cls._application = QApplication([])

    def test_tooltip_role_returns_none(self) -> None:
        model = MemoryTableModel()
        model.set_memory(create_machine().memory)

        result = model.data(
            model.index(0, 0),
            Qt.ItemDataRole.ToolTipRole
        )

        self.assertIsNone(result)


class TestCodeAnalysisTerminalWorkItem(unittest.TestCase):
    """Cover worklist continuation after a terminal instruction."""

    def setUp(self) -> None:
        diagnostics = Diagnostics()
        log_manager = LogManager()
        log_manager.configure(EmulatorConfiguration())
        machine = create_machine()
        self.memory = machine.memory
        self.analysis = CodeAnalysis(
            self.memory,
            diagnostics.reporter(DiagnosticSource.ANALYZER),
            log_manager.application_logger(DiagnosticSource.ANALYZER),
            SCHIPCInstructionSetArchitecture()
        )

    def test_exit_target_does_not_discard_initial_entry_point(self) -> None:
        # The observed target is appended after the initial entry point,
        # so the LIFO worklist processes EXIT first. The initial entry
        # must still be analyzed after that terminal path is discarded.
        self.memory.write_byte(PROGRAM_START, 0xB3)
        self.memory.write_byte(PROGRAM_START + 1, 0x00)
        self.memory.write_byte(0x300, 0x00)
        self.memory.write_byte(0x301, 0xFD)
        self.analysis.set_rom_range(PROGRAM_START, 0x302)
        self.analysis.observe_bnnn_target(PROGRAM_START, 0x300)

        self.analysis.rebuild()

        entry_row = self.analysis.find_row(PROGRAM_START)
        if entry_row is None:
            self.fail("The initial BNNN instruction was not discovered.")
        self.assertEqual(
            self.analysis.row(entry_row).status,
            CodeStatus.CODE
        )


if __name__ == "__main__":
    unittest.main()
