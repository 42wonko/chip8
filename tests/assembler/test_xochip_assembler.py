"""End-to-end assembler tests for XO-CHIP long instructions."""

import unittest

from assembler.assembler import Assembler
from assembler.classicparser import ClassicParser
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from controller.diagnostics import AssemblerDiagnostics


class TestXOChipAssembler(unittest.TestCase):
    """Verify XO-CHIP assembly, long instruction sizing and 16-bit addresses."""

    def setUp(self) -> None:
        diagnostics = AssemblerDiagnostics()
        isa = XOChipInstructionSetArchitecture()
        self.assembler = Assembler(
            diagnostics.reporter(),
            isa,
            ClassicParser(isa)
        )

    def test_forward_label_uses_four_byte_ldi_size(self) -> None:
        source = (
            "ORG 0x200\n"
            "LDI TARGET\n"
            "LD I, TARGET\n"
            "TARGET: RET"
        )

        result = self.assembler.assemble(source)

        self.assertTrue(result.success, [item.message for item in result.diagnostics])
        self.assertEqual(
            result.binary_image,
            bytes((
                0xF0, 0x00, 0x02, 0x06,
                0xA2, 0x06,
                0x00, 0xEE
            ))
        )

    def test_ldi_supports_addresses_above_classic_address_range(self) -> None:
        source = (
            "ORG 0x1234\n"
            "LDI TARGET\n"
            "TARGET: RET"
        )

        result = self.assembler.assemble(source)

        self.assertTrue(result.success, [item.message for item in result.diagnostics])
        self.assertEqual(
            result.binary_image,
            bytes((0xF0, 0x00, 0x12, 0x38, 0x00, 0xEE))
        )

    def test_ldi_can_occupy_last_four_bytes_of_address_space(self) -> None:
        result = self.assembler.assemble(
            "ORG 0xFFFC\n"
            "LDI 0xABCD"
        )

        self.assertTrue(result.success, [item.message for item in result.diagnostics])
        self.assertEqual(result.binary_image, bytes((0xF0, 0x00, 0xAB, 0xCD)))

    def test_ldi_cannot_cross_end_of_address_space(self) -> None:
        result = self.assembler.assemble(
            "ORG 0xFFFD\n"
            "LDI 0xABCD"
        )

        self.assertFalse(result.success)
        self.assertIsNone(result.binary_image)
        self.assertTrue(
            any(
                "Instruction exceeds the assembler address space." in diagnostic.message
                for diagnostic in result.diagnostics
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
