"""Tests for variable-length instruction emission by the code generator."""

import unittest
from unittest.mock import Mock

from assembler.ast import (
    AssemblyNode,
    DirectiveNode,
    InstructionNode,
    LiteralExpression,
    SourceLine,
)
from assembler.codegen import CodeGenerator
from assembler.semantic import SemanticAnalysisError
from assembler.symbol import SymbolTable
from assembler.token import SourceLocation


class TestCodeGeneratorVariableLengthInstructions(unittest.TestCase):
    """Verify instruction emission using architecture-reported sizes."""

    def setUp(self) -> None:
        self.location = SourceLocation(line=1, column=1)
        self.symbols = SymbolTable()

    def test_long_and_short_instructions_emit_correct_bytes(self) -> None:
        long_instruction = InstructionNode(
            mnemonic="LDI",
            operands=(),
            location=self.location
        )
        short_instruction = InstructionNode(
            mnemonic="CLS",
            operands=(),
            location=SourceLocation(line=2, column=1)
        )
        assembly = AssemblyNode(
            lines=(
                SourceLine(label=None, statement=long_instruction),
                SourceLine(label=None, statement=short_instruction)
            )
        )

        resolver = Mock()
        resolver.resolve.side_effect = [Mock(), Mock()]
        encoder = Mock()
        encoder.instruction_size.side_effect = [4, 2]
        encoder.encode.side_effect = [0xF000ABCD, 0x00E0]
        generator = CodeGenerator(self.symbols, resolver, encoder, 0xFFFF)

        result = generator.generate(assembly)

        self.assertEqual(result, b"\xF0\x00\xAB\xCD\x00\xE0")
        self.assertEqual(len(generator.records), 2)
        self.assertEqual(generator.records[0].address, 0x200)
        self.assertEqual(generator.records[0].data, b"\xF0\x00\xAB\xCD")
        self.assertEqual(generator.records[1].address, 0x204)
        self.assertEqual(generator.records[1].data, b"\x00\xE0")
        self.assertEqual(encoder.instruction_size.call_count, 2)

    def test_four_byte_instruction_fits_at_end_of_address_space(self) -> None:
        instruction = InstructionNode(
            mnemonic="LDI",
            operands=(),
            location=self.location
        )
        assembly = AssemblyNode(
            lines=(
                SourceLine(
                    label=None,
                    statement=DirectiveNode(
                        name="ORG",
                        operands=(
                            LiteralExpression(value=0xFFFC, location=self.location),
                        ),
                        location=self.location
                    )
                ),
                SourceLine(label=None, statement=instruction)
            )
        )
        resolver = Mock()
        resolver.resolve.return_value = Mock()
        encoder = Mock()
        encoder.instruction_size.return_value = 4
        encoder.encode.return_value = 0xF000ABCD
        generator = CodeGenerator(self.symbols, resolver, encoder, 0xFFFF)

        result = generator.generate(assembly)

        self.assertEqual(result, b"\xF0\x00\xAB\xCD")
        self.assertEqual(generator.records[0].address, 0xFFFC)
        self.assertEqual(generator.records[0].data, b"\xF0\x00\xAB\xCD")

    def test_four_byte_instruction_cannot_cross_address_limit(self) -> None:
        instruction = InstructionNode(
            mnemonic="LDI",
            operands=(),
            location=self.location
        )
        assembly = AssemblyNode(
            lines=(
                SourceLine(
                    label=None,
                    statement=DirectiveNode(
                        name="ORG",
                        operands=(
                            LiteralExpression(value=0xFFFD, location=self.location),
                        ),
                        location=self.location
                    )
                ),
                SourceLine(label=None, statement=instruction)
            )
        )
        resolver = Mock()
        resolver.resolve.return_value = Mock()
        encoder = Mock()
        encoder.instruction_size.return_value = 4
        generator = CodeGenerator(self.symbols, resolver, encoder, 0xFFFF)

        with self.assertRaisesRegex(
            SemanticAnalysisError,
            "Instruction exceeds the assembler address space."
        ):
            generator.generate(assembly)

        encoder.encode.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
