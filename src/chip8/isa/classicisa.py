"""
@file classicisa.py

@brief Classic CHIP-8 instruction set architecture.

@author
Michael Dlubatz

@copyright
MIT License
"""

from __future__ import annotations

import random
from collections.abc import Callable

from assembler.instruction import AssemblerInstruction
from assembler.operand import AssemblerOperand, AssemblerOperandType
from chip8.isa.instruction import Instruction
from chip8.isa.instructionid import InstructionId
from chip8.isa.isa import (
    ControlFlow,
    InstructionAnalysis,
    InstructionExecutionContext,
    InstructionSetArchitecture,
)
from chip8.isa.reference import InstructionReference, ReferenceAccess
from emulator.constants import (
    ADDRESS_MASK,
    BYTE_MASK,
    FONT_CHARACTER_SIZE,
    FONT_START,
    INSTRUCTION_SIZE,
    NIBBLE_MASK,
    WORD_MASK,
)
from emulator.stepresult import StepResult


class ClassicInstructionSetArchitecture(InstructionSetArchitecture):
    """
    @brief Instruction Set Architecture for Classic CHIP-8.
    """

    _ExecuteHandler = Callable[[InstructionExecutionContext, Instruction], StepResult]
    _FormatHandler = Callable[[Instruction], str]
    _ReferenceHandler = Callable[ [AssemblerInstruction], tuple[InstructionReference, ...] ]

    def __init__(self) -> None:
        """
        @brief Construct the Classic CHIP-8 ISA.
        """
        self._execute_handlers: dict[ InstructionId, ClassicInstructionSetArchitecture._ExecuteHandler ] = {
            InstructionId.SYS: self._execute_sys,
            InstructionId.CLS: self._execute_cls,
            InstructionId.RET: self._execute_ret,
            InstructionId.JP: self._execute_jp,
            InstructionId.CALL: self._execute_call,
            InstructionId.SE_BYTE: self._execute_se_byte,
            InstructionId.SNE_BYTE: self._execute_sne_byte,
            InstructionId.SE_REGISTER: self._execute_se_register,
            InstructionId.LD_BYTE: self._execute_ld_byte,
            InstructionId.ADD_BYTE: self._execute_add_byte,
            InstructionId.LD_REGISTER: self._execute_ld_register,
            InstructionId.OR: self._execute_or,
            InstructionId.AND: self._execute_and,
            InstructionId.XOR: self._execute_xor,
            InstructionId.ADD_REGISTER: self._execute_add_register,
            InstructionId.SUB: self._execute_sub,
            InstructionId.SHR: self._execute_shr,
            InstructionId.SUBN: self._execute_subn,
            InstructionId.SHL: self._execute_shl,
            InstructionId.SNE_REGISTER: self._execute_sne_register,
            InstructionId.LD_I: self._execute_ld_i,
            InstructionId.JP_V0: self._execute_jp_v0,
            InstructionId.RND: self._execute_rnd,
            InstructionId.DRW: self._execute_drw,
            InstructionId.SKP: self._execute_skp,
            InstructionId.SKNP: self._execute_sknp,
            InstructionId.LD_VX_DT: self._execute_ld_vx_dt,
            InstructionId.LD_VX_K: self._execute_ld_vx_k,
            InstructionId.LD_DT_VX: self._execute_ld_dt_vx,
            InstructionId.LD_ST_VX: self._execute_ld_st_vx,
            InstructionId.ADD_I_VX: self._execute_add_i_vx,
            InstructionId.LD_F_VX: self._execute_ld_f_vx,
            InstructionId.LD_B_VX: self._execute_ld_b_vx,
            InstructionId.LD_I_VX: self._execute_ld_i_vx,
            InstructionId.LD_VX_I: self._execute_ld_vx_i
        }

        self._format_handlers: dict[ InstructionId, ClassicInstructionSetArchitecture._FormatHandler ] = {
            InstructionId.SYS: self._format_sys,
            InstructionId.CLS: self._format_cls,
            InstructionId.RET: self._format_ret,
            InstructionId.JP: self._format_jp,
            InstructionId.CALL: self._format_call,
            InstructionId.SE_BYTE: self._format_se_byte,
            InstructionId.SNE_BYTE: self._format_sne_byte,
            InstructionId.SE_REGISTER: self._format_se_register,
            InstructionId.LD_BYTE: self._format_ld_byte,
            InstructionId.ADD_BYTE: self._format_add_byte,
            InstructionId.LD_REGISTER: self._format_ld_register,
            InstructionId.OR: self._format_or,
            InstructionId.AND: self._format_and,
            InstructionId.XOR: self._format_xor,
            InstructionId.ADD_REGISTER: self._format_add_register,
            InstructionId.SUB: self._format_sub,
            InstructionId.SHR: self._format_shr,
            InstructionId.SUBN: self._format_subn,
            InstructionId.SHL: self._format_shl,
            InstructionId.SNE_REGISTER: self._format_sne_register,
            InstructionId.LD_I: self._format_ld_i,
            InstructionId.JP_V0: self._format_jp_v0,
            InstructionId.RND: self._format_rnd,
            InstructionId.DRW: self._format_drw,
            InstructionId.SKP: self._format_skp,
            InstructionId.SKNP: self._format_sknp,
            InstructionId.LD_VX_DT: self._format_ld_vx_dt,
            InstructionId.LD_VX_K: self._format_ld_vx_k,
            InstructionId.LD_DT_VX: self._format_ld_dt_vx,
            InstructionId.LD_ST_VX: self._format_ld_st_vx,
            InstructionId.ADD_I_VX: self._format_add_i_vx,
            InstructionId.LD_F_VX: self._format_ld_f_vx,
            InstructionId.LD_B_VX: self._format_ld_b_vx,
            InstructionId.LD_I_VX: self._format_ld_i_vx,
            InstructionId.LD_VX_I: self._format_ld_vx_i
        }

        self._reference_handlers: dict[ InstructionId, ClassicInstructionSetArchitecture._ReferenceHandler ] = {
            InstructionId.SYS: self._references_none,
            InstructionId.CLS: self._references_none,
            InstructionId.RET: self._references_none,
            InstructionId.JP: self._references_none,
            InstructionId.CALL: self._references_none,
            InstructionId.SE_BYTE: self._references_se_byte,
            InstructionId.SNE_BYTE: self._references_se_byte,
            InstructionId.SE_REGISTER: self._references_se_register,
            InstructionId.LD_BYTE: self._references_ld_byte,
            InstructionId.ADD_BYTE: self._references_add_byte,
            InstructionId.LD_REGISTER: self._references_ld_register,
            InstructionId.OR: self._references_vx_vy_read_write,
            InstructionId.AND: self._references_vx_vy_read_write,
            InstructionId.XOR: self._references_vx_vy_read_write,
            InstructionId.ADD_REGISTER: self._references_vx_vy_vf,
            InstructionId.SUB: self._references_vx_vy_vf,
            InstructionId.SHR: self._references_vx_vf,
            InstructionId.SUBN: self._references_vx_vy_vf,
            InstructionId.SHL: self._references_vx_vf,
            InstructionId.SNE_REGISTER: self._references_se_register,
            InstructionId.LD_I: self._references_ld_i,
            InstructionId.JP_V0: self._references_jp_v0,
            InstructionId.RND: self._references_rnd,
            InstructionId.DRW: self._references_drw,
            InstructionId.SKP: self._references_vx_read,
            InstructionId.SKNP: self._references_vx_read,
            InstructionId.LD_VX_DT: self._references_ld_vx_dt,
            InstructionId.LD_VX_K: self._references_ld_vx_k,
            InstructionId.LD_DT_VX: self._references_ld_dt_vx,
            InstructionId.LD_ST_VX: self._references_ld_st_vx,
            InstructionId.ADD_I_VX: self._references_add_i_vx,
            InstructionId.LD_F_VX: self._references_ld_f_vx,
            InstructionId.LD_B_VX: self._references_ld_b_vx,
            InstructionId.LD_I_VX: self._references_ld_i_vx,
            InstructionId.LD_VX_I: self._references_ld_vx_i
        }

    ###############################################################################
    # Public interface
    ###############################################################################
    def decode(self, address: int, opcode: int) -> Instruction:
        """
        @brief Decode a Classic CHIP-8 opcode.

        @param address
            Address of the instruction.

        @param opcode
            Raw 16-bit opcode.

        @return
            Decoded instruction.
        """
        opcode &= WORD_MASK

        x = (opcode >> 8) & NIBBLE_MASK
        y = (opcode >> 4) & NIBBLE_MASK
        n = opcode & NIBBLE_MASK
        nn = opcode & BYTE_MASK
        nnn = opcode & ADDRESS_MASK

        instruction_id = self._decode_id(opcode)

        return Instruction(
            address=address & ADDRESS_MASK,
            opcode=opcode,
            id=instruction_id,
            x=x,
            y=y,
            n=n,
            nn=nn,
            nnn=nnn,
        )

    def assembler_address_limit(self) -> int:
        """
        @brief Return the highest address available to the assembler.
        """
        return ADDRESS_MASK

    def assembler_mnemonics(self) -> frozenset[str]:
        """
        @brief Return the assembler mnemonics supported by Classic CHIP-8.

        @return
            Classic CHIP-8 assembler instruction mnemonics.
        """
        return frozenset({
            "SYS",
            "CLS",
            "RET",
            "JP",
            "CALL",
            "SE",
            "SNE",
            "LD",
            "ADD",
            "OR",
            "AND",
            "XOR",
            "SUB",
            "SHR",
            "SUBN",
            "SHL",
            "SKP",
            "SKNP",
            "RND",
            "DRW",
        })

    def create_assembler_instruction( self, mnemonic: str, operands: tuple[AssemblerOperand, ...]) -> AssemblerInstruction:
        """
        @brief Create a Classic CHIP-8 assembler instruction.

        @param mnemonic
            Assembly instruction mnemonic.

        @param operands
            Evaluated assembler operands.

        @return
            Classic Chip-8 assembler instruction.

        @exception ValueError
            If the mnemonic or operand combination is invalid.
        """
        name = mnemonic.upper()

        if name == "CLS":
            if operands:
                raise ValueError( "CLS does not accept operands.")
            return AssemblerInstruction( id=InstructionId.CLS)

        if name == "RET":
            if operands:
                raise ValueError( "RET does not accept operands.")
            return AssemblerInstruction( id=InstructionId.RET)

        if name == "SYS":
            if len(operands) != 1:
                raise ValueError( "SYS requires exactly one operand.")
            operand = operands[0]
            if operand.type != AssemblerOperandType.ADDRESS:
                raise ValueError( "SYS requires an address operand.")
            if not 0 <= operand.value <= ADDRESS_MASK:
                raise ValueError( f"SYS address must be in the range 0x000 to 0x{ADDRESS_MASK:03X}.")
            return AssemblerInstruction( id=InstructionId.SYS, nnn=operand.value)
        if name == "JP":
            if len(operands) == 1:
                operand = operands[0]
                if operand.type != AssemblerOperandType.ADDRESS:
                    raise ValueError( "JP requires an address operand.")
                if not 0 <= operand.value <= ADDRESS_MASK:
                    raise ValueError( f"JP address must be in the range 0x000 to 0x{ADDRESS_MASK:03X}.")
                return AssemblerInstruction( id=InstructionId.JP, nnn=operand.value)
            if len(operands) == 2:
                register = operands[0]
                address = operands[1]
                if register.type != AssemblerOperandType.REGISTER:
                    raise ValueError( "JP V0, nnn requires V0 as the first operand.")
                if register.value != 0:
                    raise ValueError( "JP V0, nnn requires V0 as the first operand.")
                if address.type != AssemblerOperandType.ADDRESS:
                    raise ValueError( "JP V0, nnn requires an address as the second operand.")
                if not 0 <= address.value <= ADDRESS_MASK:
                    raise ValueError( f"JP address must be in the range 0x000 to 0x{ADDRESS_MASK:03X}.")
                return AssemblerInstruction( id=InstructionId.JP_V0, nnn=address.value)
            raise ValueError( "JP requires one or two operands.")

        if name == "CALL":
            if len(operands) != 1:
                raise ValueError( "CALL requires exactly one operand.")
            operand = operands[0]
            if operand.type != AssemblerOperandType.ADDRESS:
                raise ValueError( "CALL requires an address operand.")
            if not 0 <= operand.value <= ADDRESS_MASK:
                raise ValueError( f"CALL address must be in the range 0x000 to 0x{ADDRESS_MASK:03X}.")
            return AssemblerInstruction( id=InstructionId.CALL, nnn=operand.value)

        if name == "LD":
            if len(operands) != 2:
                raise ValueError( "LD requires exactly two operands.")
            first = operands[0]
            second = operands[1]
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_REGISTER, x=first.value, y=second.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.VALUE):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xFF:
                    raise ValueError( "LD immediate value must be in the range 0x00 to 0xFF.")
                return AssemblerInstruction( id=InstructionId.LD_BYTE, x=first.value, nn=second.value)
            if ( first.type == AssemblerOperandType.INDEX_REGISTER and second.type == AssemblerOperandType.ADDRESS):
                if not 0 <= second.value <= ADDRESS_MASK:
                    raise ValueError( f"LD I address must be in the range 0x000 to 0x{ADDRESS_MASK:03X}.")
                return AssemblerInstruction( id=InstructionId.LD_I, nnn=second.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.DELAY_REGISTER):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_VX_DT, x=first.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.KEY):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_VX_K, x=first.value)
            if ( first.type == AssemblerOperandType.DELAY_REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_DT_VX, x=second.value)
            if ( first.type == AssemblerOperandType.SOUND_REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_ST_VX, x=second.value)
            if ( first.type == AssemblerOperandType.BCD_REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_B_VX, x=second.value)
            if ( first.type == AssemblerOperandType.FONT_REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_F_VX, x=second.value)
            if ( first.type == AssemblerOperandType.INDIRECT_INDEX and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_I_VX, x=second.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.INDIRECT_INDEX):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.LD_VX_I, x=first.value)
            raise ValueError( "Invalid operand combination for LD.")

        if name == "ADD":
            if len(operands) != 2:
                raise ValueError( "ADD requires exactly two operands.")
            first = operands[0]
            second = operands[1]
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.VALUE):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xFF:
                    raise ValueError( "ADD immediate value must be in the range 0x00 to 0xFF.")
                return AssemblerInstruction( id=InstructionId.ADD_BYTE, x=first.value, nn=second.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.ADD_REGISTER, x=first.value, y=second.value)
            if ( first.type == AssemblerOperandType.INDEX_REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.ADD_I_VX, x=second.value)

        if name in ("OR", "AND", "XOR", "SUB", "SHR", "SUBN", "SHL"):
            if len(operands) != 2:
                raise ValueError( f"{name} requires exactly two operands.")
            first = operands[0]
            second = operands[1]
            if first.type != AssemblerOperandType.REGISTER:
                raise ValueError( f"{name} requires register operands.")
            if second.type != AssemblerOperandType.REGISTER:
                raise ValueError( f"{name} requires register operands.")
            if not 0 <= first.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            if not 0 <= second.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            instruction_ids = {
                "OR": InstructionId.OR,
                "AND": InstructionId.AND,
                "XOR": InstructionId.XOR,
                "SUB": InstructionId.SUB,
                "SHR": InstructionId.SHR,
                "SUBN": InstructionId.SUBN,
                "SHL": InstructionId.SHL
            }
            return AssemblerInstruction( id=instruction_ids[name], x=first.value, y=second.value)

        if name == "SKP":
            if len(operands) != 1:
                raise ValueError( "SKP requires exactly one operand.")
            operand = operands[0]
            if operand.type != AssemblerOperandType.REGISTER:
                raise ValueError( "SKP requires a register operand.")
            if not 0 <= operand.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            return AssemblerInstruction( id=InstructionId.SKP, x=operand.value)

        if name == "SKNP":
            if len(operands) != 1:
                raise ValueError( "SKNP requires exactly one operand.")
            operand = operands[0]
            if operand.type != AssemblerOperandType.REGISTER:
                raise ValueError( "SKNP requires a register operand.")
            if not 0 <= operand.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            return AssemblerInstruction( id=InstructionId.SKNP, x=operand.value)

        if name == "SE":
            if len(operands) != 2:
                raise ValueError( "SE requires exactly two operands.")
            first = operands[0]
            second = operands[1]
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.VALUE):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xFF:
                    raise ValueError( "SE immediate value must be in the range 0x00 to 0xFF.")
                return AssemblerInstruction( id=InstructionId.SE_BYTE, x=first.value, nn=second.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.SE_REGISTER, x=first.value, y=second.value)
            raise ValueError( "Invalid operand combination for SE.")
        if name == "SNE":
            if len(operands) != 2:
                raise ValueError( "SNE requires exactly two operands.")
            first = operands[0]
            second = operands[1]
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.VALUE):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xFF:
                    raise ValueError( "SNE immediate value must be in the range 0x00 to 0xFF.")
                return AssemblerInstruction( id=InstructionId.SNE_BYTE, x=first.value, nn=second.value)
            if ( first.type == AssemblerOperandType.REGISTER and second.type == AssemblerOperandType.REGISTER):
                if not 0 <= first.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                if not 0 <= second.value <= 0xF:
                    raise ValueError( "Register must be in the range V0 to VF.")
                return AssemblerInstruction( id=InstructionId.SNE_REGISTER, x=first.value, y=second.value)
            raise ValueError( "Invalid operand combination for SNE.")

        if name == "RND":
            if len(operands) != 2:
                raise ValueError( "RND requires exactly two operands.")
            register = operands[0]
            value = operands[1]
            if register.type != AssemblerOperandType.REGISTER:
                raise ValueError( "RND requires a register as the first operand.")
            if value.type != AssemblerOperandType.VALUE:
                raise ValueError( "RND requires a byte value as the second operand.")
            if not 0 <= register.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            if not 0 <= value.value <= 0xFF:
                raise ValueError( "RND value must be in the range 0x00 to 0xFF.")
            return AssemblerInstruction( id=InstructionId.RND, x=register.value, nn=value.value)

        if name == "DRW":
            if len(operands) != 3:
                raise ValueError( "DRW requires exactly three operands.")
            x_register = operands[0]
            y_register = operands[1]
            height = operands[2]
            if x_register.type != AssemblerOperandType.REGISTER:
                raise ValueError( "DRW requires a register as the first operand.")
            if y_register.type != AssemblerOperandType.REGISTER:
                raise ValueError( "DRW requires a register as the second operand.")
            if height.type != AssemblerOperandType.VALUE:
                raise ValueError( "DRW requires a value as the third operand.")
            if not 0 <= x_register.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            if not 0 <= y_register.value <= 0xF:
                raise ValueError( "Register must be in the range V0 to VF.")
            if not 0 <= height.value <= 0xF:
                raise ValueError( "DRW height must be in the range 0x0 to 0xF.")
            return AssemblerInstruction( id=InstructionId.DRW, x=x_register.value, y=y_register.value, n=height.value)

        raise ValueError( f"Unsupported Classic CHIP-8 instruction: {mnemonic}")


    def assembler_operand_signatures( self, mnemonic: str, operand_count: int) -> tuple[tuple[AssemblerOperandType, ...], ...]:
        """
        @brief Return legal operand signatures for a mnemonic.
        """
        name = mnemonic.upper()
        if name in ("CLS", "RET"):
            return ((),) if operand_count == 0 else ()
        if name == "SYS":
            return self._signatures( operand_count, (AssemblerOperandType.ADDRESS,))
        if name == "JP":
            if operand_count == 1:
                return ( (AssemblerOperandType.ADDRESS,),)
            if operand_count == 2:
                return ( ( AssemblerOperandType.REGISTER, AssemblerOperandType.ADDRESS),)
            return ()
        if name == "CALL":
            return self._signatures( operand_count, (AssemblerOperandType.ADDRESS,))
        if name in ("SE", "SNE"):
            return self._signatures(
                operand_count,
                (AssemblerOperandType.REGISTER, AssemblerOperandType.VALUE),
                (AssemblerOperandType.REGISTER, AssemblerOperandType.REGISTER)
            )
        if name == "LD":
            return self._signatures(
                operand_count,
                (AssemblerOperandType.REGISTER, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.REGISTER, AssemblerOperandType.VALUE),
                (AssemblerOperandType.INDEX_REGISTER, AssemblerOperandType.ADDRESS),
                (AssemblerOperandType.REGISTER, AssemblerOperandType.DELAY_REGISTER),
                (AssemblerOperandType.REGISTER, AssemblerOperandType.KEY),
                (AssemblerOperandType.DELAY_REGISTER, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.SOUND_REGISTER, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.BCD_REGISTER, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.FONT_REGISTER, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.INDIRECT_INDEX, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.REGISTER, AssemblerOperandType.INDIRECT_INDEX)
            )
        if name == "ADD":
            return self._signatures(
                operand_count,
                (AssemblerOperandType.REGISTER, AssemblerOperandType.VALUE),
                (AssemblerOperandType.REGISTER, AssemblerOperandType.REGISTER),
                (AssemblerOperandType.INDEX_REGISTER, AssemblerOperandType.REGISTER)
            )
        if name in ("OR", "AND", "XOR", "SUB", "SHR", "SUBN", "SHL"):
            return self._signatures(
                operand_count,
                (AssemblerOperandType.REGISTER, AssemblerOperandType.REGISTER)
            )
        if name in ("SKP", "SKNP"):
            return self._signatures( operand_count, (AssemblerOperandType.REGISTER,))
        if name == "RND":
            return self._signatures( operand_count, (AssemblerOperandType.REGISTER, AssemblerOperandType.VALUE))

        if name == "DRW":
            return self._signatures(
                operand_count,
                ( AssemblerOperandType.REGISTER, AssemblerOperandType.REGISTER, AssemblerOperandType.VALUE)
            )
        return ()

    @staticmethod
    def _signatures( operand_count: int, *signatures: tuple[AssemblerOperandType, ...]) -> tuple[tuple[AssemblerOperandType, ...], ...]:
        """
        @brief Filter operand signatures by operand count.
        """
        return tuple( signature for signature in signatures if len(signature) == operand_count)


    def assembler_instruction_size( self, mnemonic: str, operand_count: int) -> int:
        signatures = self.assembler_operand_signatures( mnemonic, operand_count)
        if not signatures:
            return 0
        return INSTRUCTION_SIZE


    def instruction_size(self, instruction: AssemblerInstruction) -> int:
        return INSTRUCTION_SIZE

    def assembler_operand( self, name: str) -> AssemblerOperand | None:
        """
        @brief Resolve a Classic CHIP-8 assembler operand name.
        """
        value = name.upper()
        special_operands = {
            "I": AssemblerOperandType.INDEX_REGISTER,
            "DT": AssemblerOperandType.DELAY_REGISTER,
            "ST": AssemblerOperandType.SOUND_REGISTER,
            "K": AssemblerOperandType.KEY,
            "F": AssemblerOperandType.FONT_REGISTER,
            "B": AssemblerOperandType.BCD_REGISTER
        }
        if value in special_operands:
            return AssemblerOperand( type=special_operands[value], value=0)
        if value.startswith("V") and len(value) == 2:
            try:
                register = int(value[1], 16)
            except ValueError:
                return None
            if 0 <= register <= 0xF:
                return AssemblerOperand( type=AssemblerOperandType.REGISTER, value=register)
        return None

    def encode(self, instruction: AssemblerInstruction) -> int:
        """
        @brief Encode an assembler instruction as a Classic CHIP-8 opcode.

        @param instruction
            Instruction to encode.

        @return
            Raw 16-bit CHIP-8 opcode.

        @exception ValueError
            If the instruction is not supported or a required operand
            is missing or outside its valid range.
        """
        match instruction.id:
            case InstructionId.SYS:
                return self._encode_nnn(0x0000, instruction.nnn)

            case InstructionId.CLS:
                return 0x00E0

            case InstructionId.RET:
                return 0x00EE

            case InstructionId.JP:
                return self._encode_nnn(0x1000, instruction.nnn)

            case InstructionId.CALL:
                return self._encode_nnn(0x2000, instruction.nnn)

            case InstructionId.SE_BYTE:
                return self._encode_x_nn(0x3000, instruction.x, instruction.nn)

            case InstructionId.SNE_BYTE:
                return self._encode_x_nn(0x4000, instruction.x, instruction.nn)

            case InstructionId.SE_REGISTER:
                return self._encode_x_y_nibble( 0x5000, instruction.x, instruction.y, 0x0,)

            case InstructionId.LD_BYTE:
                return self._encode_x_nn(0x6000, instruction.x, instruction.nn)

            case InstructionId.ADD_BYTE:
                return self._encode_x_nn(0x7000, instruction.x, instruction.nn)

            case InstructionId.LD_REGISTER:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x0,)

            case InstructionId.OR:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x1,)

            case InstructionId.AND:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x2,)

            case InstructionId.XOR:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x3,)

            case InstructionId.ADD_REGISTER:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x4,)

            case InstructionId.SUB:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x5,)

            case InstructionId.SHR:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x6,)

            case InstructionId.SUBN:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0x7,)

            case InstructionId.SHL:
                return self._encode_x_y_nibble( 0x8000, instruction.x, instruction.y, 0xE,)

            case InstructionId.SNE_REGISTER:
                return self._encode_x_y_nibble( 0x9000, instruction.x, instruction.y, 0x0,)

            case InstructionId.LD_I:
                return self._encode_nnn(0xA000, instruction.nnn)

            case InstructionId.JP_V0:
                return self._encode_nnn(0xB000, instruction.nnn)

            case InstructionId.RND:
                return self._encode_x_nn(0xC000, instruction.x, instruction.nn)

            case InstructionId.DRW:
                return self._encode_x_y_nibble( 0xD000, instruction.x, instruction.y, self._require_n(instruction.n),)

            case InstructionId.SKP:
                return self._encode_x_fixed(instruction.x, 0xE09E)

            case InstructionId.SKNP:
                return self._encode_x_fixed(instruction.x, 0xE0A1)

            case InstructionId.LD_VX_DT:
                return self._encode_x_fixed(instruction.x, 0xF007)

            case InstructionId.LD_VX_K:
                return self._encode_x_fixed(instruction.x, 0xF00A)

            case InstructionId.LD_DT_VX:
                return self._encode_x_fixed(instruction.x, 0xF015)

            case InstructionId.LD_ST_VX:
                return self._encode_x_fixed(instruction.x, 0xF018)

            case InstructionId.ADD_I_VX:
                return self._encode_x_fixed(instruction.x, 0xF01E)

            case InstructionId.LD_F_VX:
                return self._encode_x_fixed(instruction.x, 0xF029)

            case InstructionId.LD_B_VX:
                return self._encode_x_fixed(instruction.x, 0xF033)

            case InstructionId.LD_I_VX:
                return self._encode_x_fixed(instruction.x, 0xF055)

            case InstructionId.LD_VX_I:
                return self._encode_x_fixed(instruction.x, 0xF065)

            case InstructionId.UNKNOWN:
                raise ValueError("Cannot encode an unknown instruction.")

        raise ValueError(
            f"Unsupported instruction ID: {instruction.id!s}."
        )


    def execute(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        handler = self._execute_handlers.get(instruction.id)
        if handler is None:
            raise ValueError( f"No execution handler for instruction ID {instruction.id}.")
        return handler(machine, instruction)


    def format(self, instruction: Instruction) -> str:
        handler = self._format_handlers.get(instruction.id)
        if handler is None:
            raise ValueError( f"No format handler for instruction ID {instruction.id!s}.")
        return handler(instruction)


    def analyze(self, instruction: Instruction) -> InstructionAnalysis:
#        next_address = instruction.address + 2
        next_address = instruction.address + instruction.length

        match instruction.id:
            case InstructionId.RET:
                return InstructionAnalysis( control_flow=ControlFlow.RETURN, targets=(), is_code = True)

            case InstructionId.JP:
                return InstructionAnalysis( control_flow=ControlFlow.BRANCH, targets=(instruction.nnn,), is_code = True)

            case InstructionId.CALL:
                return InstructionAnalysis( control_flow=ControlFlow.CALL, targets=(instruction.nnn,), is_code = True)

            case InstructionId.SE_BYTE | InstructionId.SNE_BYTE:
                return InstructionAnalysis( control_flow=ControlFlow.CONDITIONAL_BRANCH, targets=(next_address, next_address + 2), is_code = True)

            case InstructionId.SE_REGISTER:
                if instruction.n != 0:
                    return InstructionAnalysis( control_flow=ControlFlow.TERMINATE, targets=(), is_code = True)
                return InstructionAnalysis( control_flow=ControlFlow.CONDITIONAL_BRANCH, targets=(next_address, next_address + 2), is_code = True)

            case InstructionId.SNE_REGISTER:
                return InstructionAnalysis( control_flow=ControlFlow.CONDITIONAL_BRANCH, targets=(next_address, next_address + 2), is_code = True)

            case InstructionId.JP_V0:
                return InstructionAnalysis( control_flow=ControlFlow.BRANCH, targets=(), is_code = True)

            case InstructionId.SKP | InstructionId.SKNP:
                return InstructionAnalysis( control_flow=ControlFlow.CONDITIONAL_BRANCH, targets=(next_address, next_address + 2), is_code = True)

            case InstructionId.SYS:
                return InstructionAnalysis( control_flow=ControlFlow.TERMINATE, targets=(), is_code = True)

            case InstructionId.UNKNOWN:
                return InstructionAnalysis( control_flow=ControlFlow.TERMINATE, targets=(), is_code = False)

            case _:
                return InstructionAnalysis( control_flow=ControlFlow.NEXT, targets=(next_address,), is_code = True)


    def instruction_references( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        """
        @brief Determine the resources accessed by an assembler instruction.

        @param instruction
            Resolved assembler instruction.

        @return
            Architectural resource references.
        """
        handler = self._reference_handlers.get(instruction.id)
        if handler is None:
            raise ValueError( f"Unsupported instruction ID: {instruction.id}")
        return handler(instruction)


    ###############################################################################
    # Private helpers
    ###############################################################################
    def _decode_id(self, opcode: int) -> InstructionId:
        """
        @brief Determine the instruction identifier for an opcode.

        @param opcode
            Raw 16-bit opcode.

        @return
            Instruction identifier.
        """
        match opcode & 0xF000:
            case 0x0000:
                match opcode:
                    case 0x00E0:
                        return InstructionId.CLS

                    case 0x00EE:
                        return InstructionId.RET

                    case _:
                        return InstructionId.SYS

            case 0x1000:
                return InstructionId.JP

            case 0x2000:
                return InstructionId.CALL

            case 0x3000:
                return InstructionId.SE_BYTE

            case 0x4000:
                return InstructionId.SNE_BYTE

            case 0x5000:
                if (opcode & NIBBLE_MASK) == 0:
                    return InstructionId.SE_REGISTER
                return InstructionId.UNKNOWN

            case 0x6000:
                return InstructionId.LD_BYTE

            case 0x7000:
                return InstructionId.ADD_BYTE

            case 0x8000:
                match opcode & NIBBLE_MASK:
                    case 0x0:
                        return InstructionId.LD_REGISTER

                    case 0x1:
                        return InstructionId.OR

                    case 0x2:
                        return InstructionId.AND

                    case 0x3:
                        return InstructionId.XOR

                    case 0x4:
                        return InstructionId.ADD_REGISTER

                    case 0x5:
                        return InstructionId.SUB

                    case 0x6:
                        return InstructionId.SHR

                    case 0x7:
                        return InstructionId.SUBN

                    case 0xE:
                        return InstructionId.SHL

                    case _:
                        return InstructionId.UNKNOWN

            case 0x9000:
                if (opcode & NIBBLE_MASK) == 0:
                    return InstructionId.SNE_REGISTER
                return InstructionId.UNKNOWN

            case 0xA000:
                return InstructionId.LD_I

            case 0xB000:
                return InstructionId.JP_V0

            case 0xC000:
                return InstructionId.RND

            case 0xD000:
                return InstructionId.DRW

            case 0xE000:
                match opcode & BYTE_MASK:
                    case 0x9E:
                        return InstructionId.SKP

                    case 0xA1:
                        return InstructionId.SKNP

                    case _:
                        return InstructionId.UNKNOWN

            case 0xF000:
                match opcode & BYTE_MASK:
                    case 0x07:
                        return InstructionId.LD_VX_DT

                    case 0x0A:
                        return InstructionId.LD_VX_K

                    case 0x15:
                        return InstructionId.LD_DT_VX

                    case 0x18:
                        return InstructionId.LD_ST_VX

                    case 0x1E:
                        return InstructionId.ADD_I_VX

                    case 0x29:
                        return InstructionId.LD_F_VX

                    case 0x33:
                        return InstructionId.LD_B_VX

                    case 0x55:
                        return InstructionId.LD_I_VX

                    case 0x65:
                        return InstructionId.LD_VX_I

                    case _:
                        return InstructionId.UNKNOWN

            case _:
                return InstructionId.UNKNOWN


    @staticmethod
    def _require_operand( value: int | None, name: str, maximum: int) -> int:
        """
        @brief Validate and return an assembler operand.

        @param value
            Operand value.

        @param name
            Operand name used in the error message.

        @param maximum
            Maximum valid operand value.

        @return
            Validated operand.

        @exception ValueError
            If the operand is missing or outside its valid range.
        """
        if value is None:
            raise ValueError(f"Missing operand: {name}.")

        if not 0 <= value <= maximum:
            raise ValueError(
                f"Operand {name} is outside its valid range: {value}."
            )

        return value


    @classmethod
    def _require_x(cls, value: int | None) -> int:
        """
        @brief Validate a register X operand.

        @param value
            Register number.

        @return
            Validated register number.
        """
        return cls._require_operand(value, "x", NIBBLE_MASK)


    @classmethod
    def _require_y(cls, value: int | None) -> int:
        """
        @brief Validate a register Y operand.

        @param value
            Register number.

        @return
            Validated register number.
        """
        return cls._require_operand(value, "y", NIBBLE_MASK)


    @classmethod
    def _require_n(cls, value: int | None) -> int:
        """
        @brief Validate a nibble operand.

        @param value
            Nibble value.

        @return
            Validated nibble value.
        """
        return cls._require_operand(value, "n", NIBBLE_MASK)


    @classmethod
    def _require_nn(cls, value: int | None) -> int:
        """
        @brief Validate a byte operand.

        @param value
            Byte value.

        @return
            Validated byte value.
        """
        return cls._require_operand(value, "nn", BYTE_MASK)


    @classmethod
    def _require_nnn(cls, value: int | None) -> int:
        """
        @brief Validate a 12-bit address operand.

        @param value
            Address value.

        @return
            Validated address value.
        """
        return cls._require_operand(value, "nnn", ADDRESS_MASK)


    @classmethod
    def _encode_nnn( cls, base: int, nnn: int | None) -> int:
        """
        @brief Encode an instruction containing a 12-bit address.

        @param base
            Opcode base.

        @param nnn
            12-bit address operand.

        @return
            Encoded opcode.
        """
        return base | cls._require_nnn(nnn)


    @classmethod
    def _encode_x_nn( cls, base: int, x: int | None, nn: int | None) -> int:
        """
        @brief Encode an instruction containing X and byte operands.

        @param base
            Opcode base.

        @param x
            X register.

        @param nn
            Byte operand.

        @return
            Encoded opcode.
        """
        return ( base | (cls._require_x(x) << 8) | cls._require_nn(nn))


    @classmethod
    def _encode_x_y_nibble( cls, base: int, x: int | None, y: int | None, n: int) -> int:
        """
        @brief Encode an instruction containing X, Y and nibble operands.

        @param base
            Opcode base.

        @param x
            X register.

        @param y
            Y register.

        @param n
            Low-order opcode nibble.

        @return
            Encoded opcode.
        """
        return ( base | (cls._require_x(x) << 8) | (cls._require_y(y) << 4) | n)


    @classmethod
    def _encode_x_fixed( cls, x: int | None, suffix: int) -> int:
        """
        @brief Encode an instruction containing X and a fixed suffix.

        @param x
            X register.

        @param suffix
            Fixed opcode suffix.

        @return
            Encoded opcode.
        """
        return (cls._require_x(x) << 8) | suffix


    ###############################################################################
    # Private execute methods
    ###############################################################################
    def _execute_sys(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        raise NotImplementedError(f"Opcode {instruction.opcode:04X} is not implemented.")

    def _execute_cls(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        result = StepResult()
        machine.framebuffer.clear()
        result.display_changed = True
        return result

    def _execute_ret(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        result = StepResult()
        machine.registers.pc = machine.stack.pop()
        return result

    def _execute_jp(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.registers.pc = instruction.nnn
        return StepResult()

    def _execute_call(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.stack.push(machine.registers.pc)
        machine.registers.pc = instruction.nnn
        return StepResult()

    def _execute_se_byte(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        if machine.registers[instruction.x] == instruction.nn:
            machine.registers.pc += 2
        return StepResult()

    def _execute_sne_byte(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        if machine.registers[instruction.x] != instruction.nn:
            machine.registers.pc += 2
        return StepResult()

    def _execute_se_register(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        if instruction.n != 0:
            raise NotImplementedError( f"Opcode {instruction.opcode:04X} is not implemented.")
        if machine.registers[instruction.x] == machine.registers[instruction.y]:
            machine.registers.pc += 2
        return StepResult()

    def _execute_ld_byte(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.registers.write_register(instruction.x, instruction.nn)
        return StepResult()

    def _execute_add_byte(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        value = machine.registers[instruction.x] + instruction.nn
        machine.registers.write_register(instruction.x, value)
        return StepResult()

    def _execute_ld_register(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        value = machine.registers[instruction.y]
        machine.registers.write_register(instruction.x, value)
        return StepResult()

    def _execute_or(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        value = machine.registers[instruction.x] | machine.registers[instruction.y]
        machine.registers.write_register(instruction.x, value)
        return StepResult()

    def _execute_and(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        value = machine.registers[instruction.x] & machine.registers[instruction.y]
        machine.registers.write_register(instruction.x, value)
        return StepResult()

    def _execute_xor(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        value = machine.registers[instruction.x] ^ machine.registers[instruction.y]
        machine.registers.write_register(instruction.x, value)
        return StepResult()

    def _execute_add_register(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        vx = machine.registers[instruction.x]
        vy = machine.registers[instruction.y]
        total = vx + vy
        machine.registers.write_register(0xF, 1 if total > 0xFF else 0)
        machine.registers.write_register(instruction.x, total)
        return StepResult()

    def _execute_sub(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        vx = machine.registers[instruction.x]
        vy = machine.registers[instruction.y]
        machine.registers.write_register(0xF, 1 if vx >= vy else 0)
        machine.registers.write_register(instruction.x, vx - vy)
        return StepResult()

    def _execute_shr(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        vx = machine.registers[instruction.x]
        machine.registers.write_register(0xF, vx & 0x01)
        machine.registers.write_register(instruction.x, vx >> 1)
        return StepResult()

    def _execute_subn(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        vx = machine.registers[instruction.x]
        vy = machine.registers[instruction.y]
        machine.registers.write_register(0xF, 1 if vy >= vx else 0)
        machine.registers.write_register(instruction.x, vy - vx)
        return StepResult()

    def _execute_shl(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        vx = machine.registers[instruction.x]
        machine.registers.write_register(0xF, (vx >> 7) & 0x01)
        machine.registers.write_register(instruction.x, vx << 1)
        return StepResult()

    def _execute_sne_register(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        if machine.registers[instruction.x] != machine.registers[instruction.y]:
            machine.registers.pc += 2
        return StepResult()

    def _execute_ld_i(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.registers.i = instruction.nnn
        return StepResult()

    def _execute_jp_v0(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.registers.pc = instruction.nnn + machine.registers[0]
        return StepResult()

    def _execute_rnd(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        value = random.randint(0, 0xFF) & instruction.nn
        machine.registers.write_register(instruction.x, value)
        return StepResult()

    def _execute_drw(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        result = StepResult()
        collision = False
        x = machine.registers[instruction.x]
        y = machine.registers[instruction.y]
        for row in range(instruction.n):
            sprite = machine.memory.read_byte(machine.registers.i + row)
            for bit in range(8):
                if sprite & (0x80 >> bit):
                    if machine.framebuffer.xor_pixel(x + bit, y + row):
                        collision = True
        machine.registers.write_register(0xF, 1 if collision else 0)
        result.display_changed = True
        return result

    def _execute_skp(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        if machine.keyboard.is_pressed(machine.registers[instruction.x]):
            machine.registers.pc += 2
        return StepResult()

    def _execute_sknp(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        if not machine.keyboard.is_pressed(machine.registers[instruction.x]):
            machine.registers.pc += 2
        return StepResult()

    def _execute_ld_vx_dt(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.registers.write_register(instruction.x, machine.timers.delay_timer)
        return StepResult()

    def _execute_ld_vx_k(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        key = machine.keyboard.first_pressed()
        if key is None:
            machine.registers.pc -= 2
        else:
            machine.registers.write_register(instruction.x, key)
        return StepResult()

    def _execute_ld_dt_vx(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.timers.delay_timer = machine.registers[instruction.x]
        return StepResult()

    def _execute_ld_st_vx(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.timers.sound_timer = machine.registers[instruction.x]
        return StepResult()

    def _execute_add_i_vx(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        machine.registers.i += machine.registers[instruction.x]
        return StepResult()

    def _execute_ld_f_vx(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        digit = machine.registers[instruction.x] & NIBBLE_MASK
        machine.registers.i = FONT_START + digit * FONT_CHARACTER_SIZE
        return StepResult()

    def _execute_ld_b_vx(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        result = StepResult()
        value = machine.registers[instruction.x]
        machine.memory.write_byte(machine.registers.i + 0, value // 100)
        machine.memory.write_byte(machine.registers.i + 1, (value // 10) % 10)
        machine.memory.write_byte(machine.registers.i + 2, value % 10)
        result.memory_range = (machine.registers.i, machine.registers.i + 2)
        return result

    def _execute_ld_i_vx(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        result = StepResult()
        for register in range(instruction.x + 1):
            machine.memory.write_byte( machine.registers.i + register, machine.registers[register])
        result.memory_range = (machine.registers.i, machine.registers.i + instruction.x)
        return result

    def _execute_ld_vx_i(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        for register in range(instruction.x + 1):
            value = machine.memory.read_byte(machine.registers.i + register)
            machine.registers.write_register(register, value)
        return StepResult()


    ###############################################################################
    # Private format methods
    ###############################################################################
    def _format_sys(self, instruction: Instruction) -> str:
#        raise ValueError(f"Opcode {instruction.opcode:04X} cannot be formatted.")
        return f"DW #0{instruction.nnn:03X}"

    def _format_cls(self, instruction: Instruction) -> str:
        return "CLS"

    def _format_ret(self, instruction: Instruction) -> str:
        return "RET"

    def _format_jp(self, instruction: Instruction) -> str:
        return f"JP {instruction.nnn:03X}"

    def _format_call(self, instruction: Instruction) -> str:
        return f"CALL {instruction.nnn:03X}"

    def _format_se_byte(self, instruction: Instruction) -> str:
        return f"SE V{instruction.x:X}, {instruction.nn:02X}"

    def _format_sne_byte(self, instruction: Instruction) -> str:
        return f"SNE V{instruction.x:X}, {instruction.nn:02X}"

    def _format_se_register(self, instruction: Instruction) -> str:
        if instruction.n == 0:
            return f"SE V{instruction.x:X}, V{instruction.y:X}"
        return f"DATA {instruction.opcode:04X}"

    def _format_ld_byte(self, instruction: Instruction) -> str:
        return f"LD V{instruction.x:X}, {instruction.nn:02X}"

    def _format_add_byte(self, instruction: Instruction) -> str:
        return f"ADD V{instruction.x:X}, {instruction.nn:02X}"

    def _format_ld_register(self, instruction: Instruction) -> str:
        return f"LD V{instruction.x:X}, V{instruction.y:X}"

    def _format_or(self, instruction: Instruction) -> str:
        return f"OR V{instruction.x:X}, V{instruction.y:X}"

    def _format_and(self, instruction: Instruction) -> str:
        return f"AND V{instruction.x:X}, V{instruction.y:X}"

    def _format_xor(self, instruction: Instruction) -> str:
        return f"XOR V{instruction.x:X}, V{instruction.y:X}"

    def _format_add_register(self, instruction: Instruction) -> str:
        return f"ADD V{instruction.x:X}, V{instruction.y:X}"

    def _format_sub(self, instruction: Instruction) -> str:
        return f"SUB V{instruction.x:X}, V{instruction.y:X}"

    def _format_shr(self, instruction: Instruction) -> str:
        return f"SHR V{instruction.x:X}"

    def _format_subn(self, instruction: Instruction) -> str:
        return f"SUBN V{instruction.x:X}, V{instruction.y:X}"

    def _format_shl(self, instruction: Instruction) -> str:
        return f"SHL V{instruction.x:X}"

    def _format_sne_register(self, instruction: Instruction) -> str:
        return f"DATA {instruction.opcode:04X}"

    def _format_ld_i(self, instruction: Instruction) -> str:
        return f"LD I, {instruction.nnn:03X}"

    def _format_jp_v0(self, instruction: Instruction) -> str:
        return f"JP V0, {instruction.nnn:03X}"

    def _format_rnd(self, instruction: Instruction) -> str:
        return f"RND V{instruction.x:X}, {instruction.nn:02X}"

    def _format_drw(self, instruction: Instruction) -> str:
        return f"DRW V{instruction.x:X}, V{instruction.y:X}, {instruction.n:X}"

    def _format_skp(self, instruction: Instruction) -> str:
        return f"SKP V{instruction.x:X}"

    def _format_sknp(self, instruction: Instruction) -> str:
        return f"SKNP V{instruction.x:X}"

    def _format_ld_vx_dt(self, instruction: Instruction) -> str:
        return f"LD V{instruction.x:X}, DT"

    def _format_ld_vx_k(self, instruction: Instruction) -> str:
        return f"LD V{instruction.x:X}, K"

    def _format_ld_dt_vx(self, instruction: Instruction) -> str:
        return f"LD DT, V{instruction.x:X}"

    def _format_ld_st_vx(self, instruction: Instruction) -> str:
        return f"LD ST, V{instruction.x:X}"

    def _format_add_i_vx(self, instruction: Instruction) -> str:
        return f"ADD I, V{instruction.x:X}"

    def _format_ld_f_vx(self, instruction: Instruction) -> str:
        return f"LD F, V{instruction.x:X}"

    def _format_ld_b_vx(self, instruction: Instruction) -> str:
        return f"LD B, V{instruction.x:X}"

    def _format_ld_i_vx(self, instruction: Instruction) -> str:
        return f"LD [I], V{instruction.x:X}"

    def _format_ld_vx_i(self, instruction: Instruction) -> str:
        return f"LD V{instruction.x:X}, [I]"


    ###############################################################################
    # Private references helpers
    ###############################################################################
    def _references_none( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ()


    def _references_vx_read( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ( InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ),)


    def _references_se_byte( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return self._references_vx_read(instruction)


    def _references_se_register( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ),
            InstructionReference( resource=f"V{instruction.y:X}", access=ReferenceAccess.READ)
        )


    def _references_ld_byte( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ( InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.WRITE),)


    def _references_add_byte( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ( InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ_WRITE),)


    def _references_ld_register( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.WRITE),
            InstructionReference( resource=f"V{instruction.y:X}", access=ReferenceAccess.READ)
        )


    def _references_vx_vy_read_write( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ_WRITE),
            InstructionReference( resource=f"V{instruction.y:X}", access=ReferenceAccess.READ)
        )


    def _references_vx_vy_vf( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ_WRITE),
            InstructionReference( resource=f"V{instruction.y:X}", access=ReferenceAccess.READ),
            InstructionReference( resource="VF", access=ReferenceAccess.WRITE)
        )


    def _references_vx_vf( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ_WRITE),
            InstructionReference( resource="VF", access=ReferenceAccess.WRITE)
        )


    def _references_ld_i( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ( InstructionReference( resource="I", access=ReferenceAccess.WRITE),)


    def _references_jp_v0( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ( InstructionReference( resource="V0", access=ReferenceAccess.READ),)


    def _references_rnd( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return ( InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.WRITE),)


    def _references_drw( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ),
            InstructionReference( resource=f"V{instruction.y:X}", access=ReferenceAccess.READ),
            InstructionReference( resource="I", access=ReferenceAccess.READ),
            InstructionReference( resource="VF", access=ReferenceAccess.WRITE)
        )


    def _references_ld_vx_dt( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.WRITE),
            InstructionReference( resource="DT", access=ReferenceAccess.READ)
        )


    def _references_ld_vx_k( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.WRITE),
            InstructionReference( resource="KEY", access=ReferenceAccess.READ)
        )


    def _references_ld_dt_vx( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource="DT", access=ReferenceAccess.WRITE),
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ)
        )


    def _references_ld_st_vx( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource="ST", access=ReferenceAccess.WRITE),
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ)
        )


    def _references_add_i_vx( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource="I", access=ReferenceAccess.READ_WRITE),
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ)
        )


    def _references_ld_f_vx( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource="FONT_REGISTER", access=ReferenceAccess.WRITE),
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ),
            InstructionReference( resource="I", access=ReferenceAccess.WRITE)
        )


    def _references_ld_b_vx( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        return (
            InstructionReference( resource="BCD_REGISTER", access=ReferenceAccess.WRITE),
            InstructionReference( resource=f"V{instruction.x:X}", access=ReferenceAccess.READ),
            InstructionReference( resource="I", access=ReferenceAccess.READ)
        )


    def _references_ld_i_vx( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        references = [ InstructionReference( resource="I", access=ReferenceAccess.READ) ]
        if instruction.x is not None:
            for register in range(instruction.x + 1):
                references.append( InstructionReference( resource=f"V{register:X}", access=ReferenceAccess.READ))
        return tuple(references)


    def _references_ld_vx_i( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        references = [ InstructionReference( resource="I", access=ReferenceAccess.READ) ]
        if instruction.x is not None:
            for register in range(instruction.x + 1):
                references.append( InstructionReference( resource=f"V{register:X}", access=ReferenceAccess.WRITE))
        return tuple(references)
