"""
Focused tests for remaining include-processing and ROM-loading coverage.
"""

import tempfile
import unittest
from pathlib import Path
from assembler.includeprocessor import IncludeProcessor
from controller.controller import Chip8Controller
from tests.helpers import create_controller


class TestResidualIncludeCoverage(unittest.TestCase):
    """Cover the empty-include newline handling path."""

    def test_include_without_parent_newline_does_not_add_a_line(self) -> None:
        """An unterminated INCLUDE directive must not synthesize a newline."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            main_file = root / "main.asm"
            (root / "empty.asm").write_text("", encoding="utf-8")

            result = IncludeProcessor().expand('INCLUDE "empty.asm"', main_file)

            self.assertEqual(result.source, "")
            self.assertEqual(result.line_origins, ())


class TestResidualRomLoadingCoverage(unittest.TestCase):
    """Cover the controller's oversized-ROM rejection path."""

    def test_load_rom_rejects_image_larger_than_available_memory(self) -> None:
        """Reject an oversized ROM and clear the previously selected ROM."""
        with tempfile.TemporaryDirectory() as directory:
            rom_file = Path(directory) / "oversized.ch8"
            controller: Chip8Controller = create_controller()
            memory_size = controller._machine.memory.size()
            available_size = memory_size - 0x200
            rom_file.write_bytes(bytes(available_size + 1))
            controller._current_rom = Path("previous.ch8")
            controller._current_rom_data = b"previous ROM"
            result = controller._load_rom(rom_file)

            self.assertFalse(result)
            self.assertIsNone(controller._current_rom)
            self.assertIsNone(controller._current_rom_data)


if __name__ == "__main__":
    unittest.main()
