"""
@file isa.py

@brief Abstract base class for CHIP-8 instruction set architectures.

@author
Michael Dlubatz

@copyright
MIT License"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from assembler.instruction import AssemblerInstruction
from assembler.operand import AssemblerOperand, AssemblerOperandType
from chip8.isa.instruction import Instruction
from chip8.isa.reference import InstructionReference
from emulator.stepresult import StepResult
from emulator.xochipaudio import XOChipAudio

if TYPE_CHECKING:
    from emulator.chip8framebuffer import Chip8Framebuffer
    from emulator.chip8keyboard import Chip8Keyboard
    from emulator.chip8memory import Chip8Memory
    from emulator.chip8registers import Chip8Registers
    from emulator.chip8stack import Chip8Stack
    from emulator.chip8timers import Chip8Timers


class InstructionExecutionContext(Protocol):
    """Execution state exposed to an instruction set architecture."""

    @property
    def memory(self) -> Chip8Memory: ...

    @property
    def registers(self) -> Chip8Registers: ...

    @property
    def stack(self) -> Chip8Stack: ...

    @property
    def timers(self) -> Chip8Timers: ...

    @property
    def keyboard(self) -> Chip8Keyboard: ...

    @property
    def framebuffer(self) -> Chip8Framebuffer: ...

    @property
    def user_flags(self) -> bytearray: ...

    @property
    def audio(self) -> XOChipAudio | None: ...

class ControlFlow(StrEnum):
    NEXT = "next"
    BRANCH = "branch"
    CONDITIONAL_BRANCH = "conditional_branch"
    CALL = "call"
    RETURN = "return"
    TERMINATE = "terminate"


@dataclass(frozen=True, slots=True)
class InstructionAnalysis:
    control_flow: ControlFlow
    targets: tuple[int, ...]
    is_code: bool


class InstructionSetArchitecture(ABC):
    """
    @brief Abstract base class for CHIP-8 instruction set architectures.

    An Instruction Set Architecture (ISA) defines the encoding, decoding
    and semantics of a particular CHIP-8 variant.

    Concrete implementations, such as Classic CHIP-8 or Super-CHIP,
    derive from this class and implement the behaviour of their
    respective instruction sets.
    """

    def initialize_machine(self, machine: InstructionExecutionContext) -> None:
        """Initialize ISA-specific memory or state after a machine reset.

        The default implementation is intentionally empty so Classic CHIP-8
        does not acquire Super-CHIP-only memory contents.
        """

    @abstractmethod
    def decode(self, address: int, opcode: int) -> Instruction:
        """
        @brief Decode an instruction.

        @param address
            Address of the instruction.

        @param opcode
            Raw 16-bit opcode.

        @return
            Decoded instruction.
        """
        raise NotImplementedError


    @abstractmethod
    def create_assembler_instruction( self, mnemonic: str, operands: tuple[AssemblerOperand, ...]) -> AssemblerInstruction:
        """
        @brief Construct an assembler instruction from a mnemonic and operands.

        @param mnemonic
            Assembly language instruction mnemonic.

        @param operands
            Evaluated assembler operands.

        @return
            Architecture-specific assembler instruction.

        @exception ValueError
            If the mnemonic or operand combination is invalid.
        """
        raise NotImplementedError

    @abstractmethod
    def assembler_address_limit(self) -> int:
        """
        @brief Return the highest address available to the assembler.

        @return
            Highest valid absolute address.
        """
        raise NotImplementedError

    @abstractmethod
    def assembler_mnemonics(self) -> frozenset[str]:
        """
        @brief Return the assembler instruction mnemonics supported by this ISA.

        @return
            Set of assembler instruction mnemonics.
        """
        raise NotImplementedError

    @abstractmethod
    def assembler_operand_signatures( self, mnemonic: str, operand_count: int) -> tuple[tuple[AssemblerOperandType, ...], ...]:
        """
        @brief Return legal assembler operand signatures for an instruction.

        @param mnemonic
            Assembly instruction mnemonic.

        @param operand_count
            Number of operands supplied by the source.

        @return
            Legal operand type combinations for the mnemonic.
        """
        raise NotImplementedError


    @abstractmethod
    def assembler_instruction_size( self, mnemonic: str, operand_count: int) -> int:
        """
        @brief Return the encoded size of an assembler instruction.
        @param mnemonic
            Assembly instruction mnemonic.
        @param operand_count
            Number of operands used by the instruction.
        @return
            Instruction size in bytes, or zero when the instruction
            cannot be sized by this ISA.
        """
        raise NotImplementedError

    @abstractmethod
    def assembler_operand( self, name: str) -> AssemblerOperand | None:
        """
        @brief Resolve an architecture-specific assembler operand name.
        @param name
            Operand identifier as written in the assembly source.
        @return
            Resolved assembler operand, or None when the name is not an
            architecture-specific operand.
        """
        raise NotImplementedError

    @abstractmethod
    def encode(self, instruction: AssemblerInstruction) -> int:
        """
        @brief Encode an assembler instruction.
        @param instruction
            Instruction to encode.
        @return
            Raw 16-bit machine opcode.
        """
        raise NotImplementedError

    @abstractmethod
    def execute(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """
        @brief Execute a decoded instruction.
        @param machine
            Execution context whose state is modified.
        @param instruction
            Decoded instruction.
        @return
            Execution result.
        """
        raise NotImplementedError

    @abstractmethod
    def format(self, instruction: Instruction) -> str:
        """
        @brief Format a decoded instruction.
        @param instruction
            Decoded instruction.
        @return
            Assembly language representation.
        """
        raise NotImplementedError

    @abstractmethod
    def analyze(self, instruction: Instruction) -> InstructionAnalysis:
        """
        @brief Perform static analysis of a decoded instruction.
        @param instruction
            Decoded instruction.
        @return
            Static control-flow information for the instruction.
        """
        raise NotImplementedError

    @abstractmethod
    def instruction_references( self, instruction: AssemblerInstruction) -> tuple[InstructionReference, ...]:
        """
        @brief Determine the architectural resources accessed by an instruction.

        @param instruction
            Resolved assembler instruction.

        @return
            Resources accessed by the instruction and their access modes.
        """
        raise NotImplementedError

