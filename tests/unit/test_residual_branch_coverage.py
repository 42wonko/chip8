"""Residual branch and wrapper coverage tests."""

import unittest
from unittest.mock import MagicMock

from chip8.isa.isa import ControlFlow, InstructionAnalysis
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from controller.codeanalysis import CodeAnalysis, CodeStatus
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from controller.emulatorconfiguration import EmulatorConfiguration
from controller.logging import LogManager
from emulator.constants import PROGRAM_START
from emulator.xochipmachine import XOChipMachine
from tests.helpers import create_controller, create_machine


class TestResidualControllerCoverage(unittest.TestCase):
    """Cover remaining controller property and INCLUDE error paths."""

    def test_assembler_include_path_property_round_trip(self) -> None:
        controller = create_controller()

        controller.assembler_include_path = "/tmp/assembler-includes"

        self.assertEqual(controller.assembler_include_path, "/tmp/assembler-includes")

    def test_include_without_saved_source_file_reports_error(self) -> None:
        controller = create_controller()
        controller.ensure_assembler_source_file = MagicMock(return_value=True)
        controller._assembler_source_file = None

        result = controller.assemble_source(
            'INCLUDE "part.asm"\n',
            None,
            MagicMock()
        )

        self.assertFalse(result)
        messages = [
            diagnostic.message
            for diagnostic in controller._assembler_diagnostics
        ]
        self.assertIn(
            "Unable to resolve INCLUDE directive without a source file.",
            messages
        )


class TestResidualCodeAnalysisCoverage(unittest.TestCase):
    """Cover the public decode wrapper and the one-target branch fallback."""

    def setUp(self) -> None:
        self.diagnostics = Diagnostics()
        log_manager = LogManager()
        configuration = EmulatorConfiguration()
        log_manager.configure(configuration)
        machine = create_machine()
        self.memory = machine.memory
        self.analysis = CodeAnalysis(
            self.memory,
            self.diagnostics.reporter(DiagnosticSource.ANALYZER),
            log_manager.application_logger(DiagnosticSource.ANALYZER),
            machine.isa
        )

    def test_public_decode_instruction_returns_decoded_instruction(self) -> None:
        self.memory.write_byte(PROGRAM_START, 0x60)
        self.memory.write_byte(PROGRAM_START + 1, 0x01)

        instruction = self.analysis.decode_instruction(PROGRAM_START)

        self.assertIsNotNone(instruction)
        self.assertEqual(instruction.address, PROGRAM_START)

    def test_conditional_branch_with_single_target_uses_supplied_targets(self) -> None:
        self.memory.write_byte(PROGRAM_START, 0x30)
        self.memory.write_byte(PROGRAM_START + 1, 0x01)
        self.memory.write_byte(PROGRAM_START + 2, 0x60)
        self.memory.write_byte(PROGRAM_START + 3, 0x02)
        self.analysis.set_rom_range(PROGRAM_START, PROGRAM_START + 4)
        self.analysis._isa.analyze = MagicMock(
            return_value=InstructionAnalysis(
                ControlFlow.CONDITIONAL_BRANCH,
                (PROGRAM_START + 2,),
                True
            )
        )

        self.analysis.rebuild()

        row = self.analysis.row(self.analysis.find_row(PROGRAM_START + 2))
        self.assertEqual(row.status, CodeStatus.CODE)


class TestResidualXOChipCoverage(unittest.TestCase):
    """Cover the non-skipping path of XO-CHIP SNE Vx, byte."""

    def test_sne_byte_does_not_skip_when_register_equals_immediate(self) -> None:
        machine = XOChipMachine(MagicMock(), MagicMock(), MagicMock())
        isa = XOChipInstructionSetArchitecture()
        machine.set_isa(isa)
        machine.registers.pc = PROGRAM_START
        machine.registers.write_register(0, 0x42)
        instruction = isa.decode(PROGRAM_START, 0x4042)

        isa.execute(machine, instruction)

        self.assertEqual(machine.registers.pc, PROGRAM_START)
