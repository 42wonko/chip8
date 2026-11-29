"""Assembler interface tests for the XO-CHIP ISA."""

import unittest

from assembler.instruction import AssemblerInstruction
from assembler.operand import AssemblerOperand, AssemblerOperandType
from chip8.isa.instructionid import InstructionId
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from emulator.constants import INSTRUCTION_SIZE, WORD_MASK


class TestXOChipAssemblerInterface(unittest.TestCase):
    """Verify XO-CHIP-specific assembler instructions and address limits."""

    def setUp(self) -> None:
        self.isa = XOChipInstructionSetArchitecture()

    def test_ldi_is_an_available_mnemonic(self) -> None:
        self.assertIn("LDI", self.isa.assembler_mnemonics())

    def test_ldi_operand_signature_and_size(self) -> None:
        self.assertEqual(
            self.isa.assembler_operand_signatures("LDI", 1),
            ((AssemblerOperandType.ADDRESS,),)
        )
        self.assertEqual(self.isa.assembler_operand_signatures("LDI", 0), ())
        self.assertEqual(self.isa.assembler_operand_signatures("LDI", 2), ())
        self.assertEqual(self.isa.assembler_instruction_size("LDI", 1), 4)
        self.assertEqual(self.isa.assembler_instruction_size("LDI", 0), 0)
        self.assertEqual(self.isa.assembler_instruction_size("LDI", 2), 0)

    def test_ldi_constructs_and_encodes_long_load(self) -> None:
        instruction = self.isa.create_assembler_instruction(
            "LDI",
            (AssemblerOperand(AssemblerOperandType.ADDRESS, 0xABCD),)
        )

        self.assertIs(instruction.id, InstructionId.LD_I_LONG)
        self.assertEqual(instruction.immediate, 0xABCD)
        self.assertEqual(self.isa.instruction_size(instruction), 4)
        self.assertEqual(self.isa.encode(instruction), 0xF000ABCD)

    def test_ldi_mnemonic_is_case_insensitive(self) -> None:
        instruction = self.isa.create_assembler_instruction(
            "ldi",
            (AssemblerOperand(AssemblerOperandType.ADDRESS, 0x1234),)
        )

        self.assertIs(instruction.id, InstructionId.LD_I_LONG)
        self.assertEqual(instruction.immediate, 0x1234)

    def test_ldi_accepts_16_bit_immediate_boundaries(self) -> None:
        for immediate in (0, WORD_MASK):
            with self.subTest(immediate=immediate):
                instruction = self.isa.create_assembler_instruction(
                    "LDI",
                    (AssemblerOperand(AssemblerOperandType.ADDRESS, immediate),)
                )
                self.assertEqual(instruction.immediate, immediate)
                self.assertEqual(
                    self.isa.encode(instruction),
                    0xF0000000 | immediate
                )

    def test_ldi_rejects_invalid_operand_counts(self) -> None:
        operand = AssemblerOperand(AssemblerOperandType.ADDRESS, 0x1234)

        for operands in ((), (operand, operand)):
            with self.subTest(operands=operands):
                with self.assertRaises(ValueError):
                    self.isa.create_assembler_instruction("LDI", operands)

    def test_ldi_rejects_non_address_operand(self) -> None:
        operand = AssemblerOperand(AssemblerOperandType.VALUE, 0x1234)

        with self.assertRaises(ValueError):
            self.isa.create_assembler_instruction("LDI", (operand,))

    def test_ldi_rejects_immediate_outside_16_bit_range(self) -> None:
        for immediate in (-1, WORD_MASK + 1):
            with self.subTest(immediate=immediate):
                operand = AssemblerOperand(AssemblerOperandType.ADDRESS, immediate)

                with self.assertRaises(ValueError):
                    self.isa.create_assembler_instruction("LDI", (operand,))

    def test_ldi_encoder_rejects_missing_or_invalid_immediate(self) -> None:
        for immediate in (None, -1, WORD_MASK + 1):
            with self.subTest(immediate=immediate):
                instruction = AssemblerInstruction(
                    id=InstructionId.LD_I_LONG,
                    immediate=immediate
                )

                with self.assertRaises(ValueError):
                    self.isa.encode(instruction)

    def test_xochip_assembler_address_limit_is_16_bit(self) -> None:
        self.assertEqual(self.isa.assembler_address_limit(), WORD_MASK)

    def test_classic_ld_i_remains_a_two_byte_12_bit_instruction(self) -> None:
        instruction = self.isa.create_assembler_instruction(
            "LD",
            (
                AssemblerOperand(AssemblerOperandType.INDEX_REGISTER, 0),
                AssemblerOperand(AssemblerOperandType.ADDRESS, 0x0ABC)
            )
        )

        self.assertIs(instruction.id, InstructionId.LD_I)
        self.assertEqual(self.isa.encode(instruction), 0xAABC)
        self.assertEqual(self.isa.instruction_size(instruction), INSTRUCTION_SIZE)

        with self.assertRaises(ValueError):
            self.isa.create_assembler_instruction(
                "LD",
                (
                    AssemblerOperand(AssemblerOperandType.INDEX_REGISTER, 0),
                    AssemblerOperand(AssemblerOperandType.ADDRESS, 0x1000)
                )
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
