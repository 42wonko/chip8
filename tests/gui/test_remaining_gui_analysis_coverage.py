"""Tests for the remaining reachable GUI and code-analysis coverage paths."""

from __future__ import annotations

import unittest
from unittest.mock import Mock

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QPainter, QPixmap
from PyQt6.QtWidgets import QApplication

from chip8.isa.classicisa import ClassicInstructionSetArchitecture
from controller.codeanalysis import CodeAnalysis, CodeStatus
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from controller.emulatorconfiguration import EmulationMode, EmulatorConfiguration
from controller.logging import LogManager
from emulator.chip8memory import Chip8Memory
from emulator.constants import PROGRAM_START
from gui.configdialog import ConfigDialog
from gui.linenumbertextedit import LineNumberTextEdit
from gui.memorytablemodel import MemoryTableModel
from tests.helpers import create_machine


class QtTestCase(unittest.TestCase):
    """Base class that initializes QApplication for widget tests."""

    _application: QApplication

    @classmethod
    def setUpClass(cls) -> None:
        application = QApplication.instance()
        if application is None:
            application = QApplication([])
        cls._application = application


class TestRemainingConfigDialogCoverage(QtTestCase):
    """Cover the XO-CHIP branch of emulation-mode selection."""

    def test_selected_emulation_mode_returns_xochip(self) -> None:
        dialog = ConfigDialog()
        dialog.XORadioButton.setChecked(True)

        self.assertEqual(
            dialog._selected_emulation_mode(),
            EmulationMode.XOCHIP
        )

        dialog.close()
        dialog.deleteLater()


class TestRemainingMemoryTableModelCoverage(QtTestCase):
    """Cover a background-role request when no highlight is active."""

    def test_background_role_without_highlight_returns_none(self) -> None:
        model = MemoryTableModel()
        memory = Chip8Memory(Mock(), Mock())
        model.set_memory(memory)

        self.assertIsNone(
            model.data(
                model.index(0, 0),
                Qt.ItemDataRole.BackgroundRole
            )
        )


class TestRemainingLineNumberTextEditCoverage(QtTestCase):
    """Cover visible text blocks above a partially repainted region."""

    def test_paint_skips_blocks_above_update_rectangle(self) -> None:
        editor = LineNumberTextEdit()
        editor.setPlainText("\\n".join(f"line {number}" for number in range(1, 20)))
        editor.resize(600, 400)
        editor.show()
        self._application.processEvents()

        line_height = editor.fontMetrics().height()
        area = editor._line_number_area
        pixmap = QPixmap(area.size())
        painter = QPainter(pixmap)
        try:
            editor._paint_line_numbers(
                painter,
                QRect(
                    0,
                    line_height * 3,
                    area.width(),
                    line_height * 2
                )
            )
        finally:
            painter.end()

        self.assertFalse(pixmap.isNull())
        editor.close()
        editor.deleteLater()


class TestRemainingCodeAnalysisCoverage(unittest.TestCase):
    """Cover continuation of the worklist after a terminating path."""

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
            ClassicInstructionSetArchitecture()
        )

    def test_terminate_target_does_not_discard_other_worklist_items(self) -> None:
        # Observed targets are appended after the initial entry point and
        # therefore processed first by the LIFO worklist. Address 0x300
        # contains SYS (the zero-filled memory word), which terminates only
        # that path. The initial entry point must still be analyzed.
        self.memory.write_byte(PROGRAM_START, 0xB3)
        self.memory.write_byte(PROGRAM_START + 1, 0x00)
        self.analysis.set_rom_range(PROGRAM_START, 0x302)
        self.analysis.observe_bnnn_target(PROGRAM_START, 0x300)

        self.analysis.rebuild()

        row_index = self.analysis.find_row(PROGRAM_START)
        if row_index is None:
            self.fail("The initial BNNN instruction was not discovered.")
        self.assertEqual(
            self.analysis.row(row_index).status,
            CodeStatus.CODE
        )


if __name__ == "__main__":
    unittest.main()
