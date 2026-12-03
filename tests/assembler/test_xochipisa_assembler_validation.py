"""Assembler validation and encoding tests for XO-CHIP instructions."""

import unittest

from assembler.instruction import AssemblerInstruction
from assembler.operand import AssemblerOperand, AssemblerOperandType
from chip8.isa.instructionid import InstructionId
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture


class TestXOChipAssemblerValidation(unittest.TestCase):
    """Cover operand validation and encoding for XO-CHIP instructions."""

    def setUp(self) -> None:
        self.isa = XOChipInstructionSetArchitecture()

    @staticmethod
    def operand(operand_type: AssemblerOperandType, value: int) -> AssemblerOperand:
        """Create an evaluated operand for an ISA assembler-interface test.

        @param operand_type
            Type of the operand.
        @param value
            Evaluated operand value.

        @return
            The constructed assembler operand.
        """
        return AssemblerOperand(operand_type, value)

    def test_xochip_mnemonics_are_available(self) -> None:
        for mnemonic in ("PLANE", "AUDIO", "PITCH"):
            with self.subTest(mnemonic=mnemonic):
                self.assertIn(mnemonic, self.isa.assembler_mnemonics())

    def test_plane_constructs_and_encodes_valid_masks(self) -> None:
        for mask in range(4):
            with self.subTest(mask=mask):
                instruction = self.isa.create_assembler_instruction(
                    "PLANE",
                    (self.operand(AssemblerOperandType.VALUE, mask),)
                )

                self.assertIs(instruction.id, InstructionId.PLANE_SELECT)
                self.assertEqual(instruction.x, mask)
                self.assertEqual(self.isa.encode(instruction), 0xF001 | (mask << 8))

    def test_plane_rejects_invalid_operand_counts(self) -> None:
        operand = self.operand(AssemblerOperandType.VALUE, 1)

        for operands in ((), (operand, operand)):
            with self.subTest(operands=operands):
                with self.assertRaises(ValueError):
                    self.isa.create_assembler_instruction("PLANE", operands)

    def test_plane_rejects_non_value_operand(self) -> None:
        operand = self.operand(AssemblerOperandType.REGISTER, 1)

        with self.assertRaises(ValueError):
            self.isa.create_assembler_instruction("PLANE", (operand,))

    def test_plane_rejects_masks_outside_valid_range(self) -> None:
        for mask in (-1, 4):
            with self.subTest(mask=mask):
                operand = self.operand(AssemblerOperandType.VALUE, mask)

                with self.assertRaises(ValueError):
                    self.isa.create_assembler_instruction("PLANE", (operand,))

    def test_audio_constructs_and_encodes_without_operands(self) -> None:
        instruction = self.isa.create_assembler_instruction("AUDIO", ())

        self.assertIs(instruction.id, InstructionId.AUDIO_LOAD)
        self.assertEqual(self.isa.encode(instruction), 0xF002)

    def test_audio_rejects_operands(self) -> None:
        operand = self.operand(AssemblerOperandType.VALUE, 1)

        with self.assertRaises(ValueError):
            self.isa.create_assembler_instruction("AUDIO", (operand,))

    def test_pitch_constructs_and_encodes_valid_registers(self) -> None:
        for register in (0, 15):
            with self.subTest(register=register):
                instruction = self.isa.create_assembler_instruction(
                    "PITCH",
                    (self.operand(AssemblerOperandType.REGISTER, register),)
                )

                self.assertIs(instruction.id, InstructionId.AUDIO_PITCH)
                self.assertEqual(instruction.x, register)
                self.assertEqual(
                    self.isa.encode(instruction),
                    0xF03A | (register << 8)
                )

    def test_pitch_rejects_invalid_operand_counts(self) -> None:
        operand = self.operand(AssemblerOperandType.REGISTER, 0)

        for operands in ((), (operand, operand)):
            with self.subTest(operands=operands):
                with self.assertRaises(ValueError):
                    self.isa.create_assembler_instruction("PITCH", operands)

    def test_pitch_rejects_non_register_operand(self) -> None:
        operand = self.operand(AssemblerOperandType.VALUE, 0)

        with self.assertRaises(ValueError):
            self.isa.create_assembler_instruction("PITCH", (operand,))

    def test_operand_signatures_for_plane_audio_and_pitch(self) -> None:
        self.assertEqual(
            self.isa.assembler_operand_signatures("PLANE", 1),
            ((AssemblerOperandType.VALUE,),)
        )
        self.assertEqual(self.isa.assembler_operand_signatures("PLANE", 0), ())
        self.assertEqual(self.isa.assembler_operand_signatures("PLANE", 2), ())

        self.assertEqual(self.isa.assembler_operand_signatures("AUDIO", 0), ((),))
        self.assertEqual(self.isa.assembler_operand_signatures("AUDIO", 1), ())

        self.assertEqual(
            self.isa.assembler_operand_signatures("PITCH", 1),
            ((AssemblerOperandType.REGISTER,),)
        )
        self.assertEqual(self.isa.assembler_operand_signatures("PITCH", 0), ())
        self.assertEqual(self.isa.assembler_operand_signatures("PITCH", 2), ())

    def test_plane_encoder_rejects_missing_or_out_of_range_mask(self) -> None:
        for mask in (None, -1, 4):
            with self.subTest(mask=mask):
                instruction = AssemblerInstruction(
                    id=InstructionId.PLANE_SELECT,
                    x=mask
                )

                with self.assertRaises(ValueError):
                    self.isa.encode(instruction)

    def test_pitch_encoder_rejects_missing_or_out_of_range_register(self) -> None:
        for register in (None, -1, 16):
            with self.subTest(register=register):
                instruction = AssemblerInstruction(
                    id=InstructionId.AUDIO_PITCH,
                    x=register
                )

                with self.assertRaises(ValueError):
                    self.isa.encode(instruction)


if __name__ == "__main__":
    unittest.main(verbosity=2)
