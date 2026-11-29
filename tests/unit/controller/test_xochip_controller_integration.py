"""XO-CHIP controller integration regression tests."""

import unittest
from pathlib import Path
from unittest.mock import MagicMock

from assembler.target import Target
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from controller.controller import Chip8Controller
from controller.emulatorconfiguration import EmulationMode, EmulatorConfiguration
from emulator.constants import PROGRAM_START
from emulator.xochipmachine import XOChipMachine
from tests.helpers import create_controller


class TestXOChipControllerIntegration(unittest.TestCase):
    """Verify XO-CHIP selection and architecture-switch integration."""

    def test_create_emulator_isa_selects_xochip(self) -> None:
        isa = Chip8Controller._create_emulator_isa(EmulationMode.XOCHIP)

        self.assertIsInstance(isa, XOChipInstructionSetArchitecture)

    def test_create_assembler_supports_xochip_long_immediate(self) -> None:
        controller = create_controller()

        assembler = controller._create_assembler(Target.XOCHIP)
        result = assembler.assemble("LDI 0xABCD\n")

        self.assertIsInstance(assembler._isa, XOChipInstructionSetArchitecture)
        self.assertIs(assembler._parser._isa, assembler._isa)
        self.assertTrue(result.success, [item.message for item in result.diagnostics])
        self.assertEqual(result.binary_image, bytes((0xF0, 0x00, 0xAB, 0xCD)))

    def test_switching_to_xochip_rebinds_machine_memory_and_analysis(self) -> None:
        controller = create_controller()
        rom_data = bytes((0xF0, 0x00, 0xAB, 0xCD))
        controller._current_rom = Path("xochip-rom.ch8")
        controller._current_rom_data = rom_data

        dialog = controller._main_window.config_dialog

        def accept_xochip_configuration() -> bool:
            dialog.configuration = EmulatorConfiguration(
                emulation_mode=EmulationMode.XOCHIP
            )
            return True

        controller._main_window.configure = MagicMock(
            side_effect=accept_xochip_configuration
        )

        controller.configure()

        self.assertIsInstance(controller.machine, XOChipMachine)
        self.assertIsInstance(
            controller.machine.isa,
            XOChipInstructionSetArchitecture
        )
        self.assertEqual(len(controller.machine.memory), 65536)
        self.assertEqual(
            controller.machine.memory.read_byte(PROGRAM_START),
            rom_data[0]
        )
        self.assertEqual(
            controller.machine.memory.read_byte(PROGRAM_START + 3),
            rom_data[3]
        )
        self.assertIs(controller._memory_model._memory, controller.machine.memory)
        self.assertIs(controller._code_analysis._memory, controller.machine.memory)
        self.assertIs(controller._code_analysis._isa, controller.machine.isa)
        self.assertEqual(controller._code_analysis._rom_start, PROGRAM_START)
        self.assertEqual(
            controller._code_analysis._rom_end,
            PROGRAM_START + len(rom_data)
        )

    def test_discarding_oversized_rom_clears_code_analysis_rom_range(self) -> None:
        controller = create_controller(
            EmulatorConfiguration(emulation_mode=EmulationMode.XOCHIP)
        )
        oversized_rom = bytes(4096 - PROGRAM_START + 1)
        controller._current_rom = Path("large-rom.ch8")
        controller._current_rom_data = oversized_rom
        controller._code_analysis.set_rom_range(
            PROGRAM_START,
            PROGRAM_START + len(oversized_rom)
        )

        dialog = controller._main_window.config_dialog

        def accept_classic_configuration() -> bool:
            dialog.configuration = EmulatorConfiguration(
                emulation_mode=EmulationMode.CLASSIC
            )
            return True

        controller._main_window.configure = MagicMock(
            side_effect=accept_classic_configuration
        )

        controller.configure()

        self.assertIsNone(controller.current_rom)
        self.assertIsNone(controller._current_rom_data)
        self.assertEqual(controller._code_analysis._rom_start, PROGRAM_START)
        self.assertEqual(controller._code_analysis._rom_end, PROGRAM_START)


if __name__ == "__main__":
    unittest.main(verbosity=2)
