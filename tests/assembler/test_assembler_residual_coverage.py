"""
Focused tests for remaining assembler coverage paths.
"""

import unittest
from pathlib import Path

from assembler.ast import (
    AssemblyNode,
    DirectiveNode,
    Expression,
    ExpressionType,
    SourceLine,
)
from assembler.codegen import CodeGenerator
from assembler.includeprocessor import SourceOrigin
from assembler.listing import ListingGenerator
from assembler.semantic import SemanticAnalysisError, SymbolCollector
from assembler.symbol import SymbolTable
from assembler.token import SourceLocation
from chip8.isa.classicisa import ClassicInstructionSetArchitecture


class TestAssemblerResidualCoverage(unittest.TestCase):
    """Cover small residual branches in assembler helpers."""

    def setUp(self) -> None:
        """Create common source location and classic ISA objects."""
        self.location = SourceLocation(line=1, column=1)
        self.isa = ClassicInstructionSetArchitecture()

    def test_symbol_collector_wraps_locationless_expression_error(self) -> None:
        """Use the directive location when an expression error has no location."""
        unsupported_expression = Expression(
            type=ExpressionType.LITERAL,
            location=self.location
        )
        assembly = AssemblyNode(
            lines=(
                SourceLine(
                    label=None,
                    statement=DirectiveNode(
                        name="ORG",
                        operands=(unsupported_expression,),
                        location=self.location
                    )
                ),
            )
        )

        with self.assertRaises(SemanticAnalysisError) as context:
            SymbolCollector(SymbolTable(), self.isa).collect(assembly)

        self.assertEqual(context.exception.location, self.location)
        self.assertIn("Unsupported expression type: Expression", str(context.exception))

    def test_write_word_writes_big_endian_bytes(self) -> None:
        """Write both bytes of an opcode into adjacent image addresses."""
        image: dict[int, int] = {}

        CodeGenerator._write_word(image, 0x234, 0xABCD)

        self.assertEqual(image, {0x234: 0xAB, 0x235: 0xCD})

    def test_listing_uses_expanded_source_line_when_origins_are_short(self) -> None:
        """Fall back to the expanded line number when origin data is incomplete."""
        listing = ListingGenerator().generate(
            source="CLS\nRET",
            records=(),
            symbols=SymbolTable(),
            references=(),
            generate_cross_reference=False,
            line_origins=(SourceOrigin(Path("included.asm"), 17),)
        )

        lines = listing.splitlines()
        self.assertIn("included.asm:17", lines[0])
        self.assertTrue(lines[1].startswith("   2  "))
        self.assertIn("RET", lines[1])


if __name__ == "__main__":
    unittest.main()
