"""XO-CHIP instruction set architecture."""

from __future__ import annotations

from dataclasses import replace

from assembler.instruction import AssemblerInstruction
from assembler.operand import AssemblerOperand, AssemblerOperandType
from audio.xochipaudio import XOChipAudio
from chip8.isa.instruction import Instruction
from chip8.isa.instructionid import InstructionId
from chip8.isa.isa import ControlFlow, InstructionAnalysis, InstructionExecutionContext
from chip8.isa.superchip11isa import SuperChip11InstructionSetArchitecture
from chip8.isa.xochipinstruction import XOChipInstruction
from emulator.constants import DISPLAY_WIDTH, WORD_MASK
from emulator.stepresult import StepResult
from emulator.xochipframebuffer import XOChipFramebuffer


class XOChipInstructionSetArchitecture(SuperChip11InstructionSetArchitecture):
    """Super-CHIP 1.1 extended with XO-CHIP instruction decoding."""

    def __init__(self) -> None:
        super().__init__()
        self._execute_handlers.update({
            InstructionId.LD_I_LONG: self._execute_ld_i_long,
            InstructionId.LD_I_VX_RANGE: self._execute_ld_i_vx_range,
            InstructionId.LD_VX_RANGE_I: self._execute_ld_vx_range_i,
            InstructionId.SE_BYTE: self._execute_se_byte,
            InstructionId.SNE_BYTE: self._execute_sne_byte,
            InstructionId.SE_REGISTER: self._execute_se_register,
            InstructionId.SNE_REGISTER: self._execute_sne_register,
            InstructionId.SKP: self._execute_skp,
            InstructionId.SKNP: self._execute_sknp,
            InstructionId.DRW: self._execute_drw,
            InstructionId.DRW_16: self._execute_drw_16,
            InstructionId.SCROLL_UP: self._execute_scroll_up,
            InstructionId.PLANE_SELECT: self._execute_plane_select,
            InstructionId.AUDIO_LOAD: self._execute_audio_load,
            InstructionId.AUDIO_PITCH: self._execute_audio_pitch
        })
        self._format_handlers.update({
            InstructionId.LD_I_LONG: self._format_ld_i_long,
            InstructionId.LD_I_VX_RANGE: self._format_ld_i_vx_range,
            InstructionId.LD_VX_RANGE_I: self._format_ld_vx_range_i,
            InstructionId.SCROLL_UP: self._format_scroll_up,
            InstructionId.PLANE_SELECT: self._format_plane_select,
            InstructionId.AUDIO_LOAD: self._format_audio_load,
            InstructionId.AUDIO_PITCH: self._format_audio_pitch
        })
        self._reference_handlers.update({
            InstructionId.LD_I_LONG: self._references_ld_i,
            InstructionId.SCROLL_UP: self._references_none,
            InstructionId.PLANE_SELECT: self._references_none,
            InstructionId.AUDIO_LOAD: self._references_none,
            InstructionId.AUDIO_PITCH: self._references_vx_read
        })

    def decode(self, address: int, opcode: int) -> Instruction:
        """Decode a two-byte XO-CHIP instruction.

        F000 is reserved for the four-byte decoding path.

        @param address
            Address of the instruction.

        @param opcode
            Raw 16-bit opcode.

        @return
            Decoded two-byte instruction.
        """
        opcode &= WORD_MASK
        if opcode == 0xF000:
            raise ValueError("XO-CHIP F000 requires a 16-bit immediate word.")
        instruction = super().decode(address, opcode)
        return replace(instruction, address=address & WORD_MASK)

    def _decode_id(self, opcode: int) -> InstructionId:
        """Decode XO-CHIP-only register-range and user-flag instructions.
        @param opcode
            Raw 16-bit opcode.
        @return
            Decoded instruction identifier.
        """
        if opcode & 0xF00F == 0x5002:
            return InstructionId.LD_I_VX_RANGE
        if opcode & 0xF00F == 0x5003:
            return InstructionId.LD_VX_RANGE_I
        if opcode & 0xF0FF == 0xF075:
            return InstructionId.LD_R_VX
        if opcode & 0xF0FF == 0xF085:
            return InstructionId.LD_VX_R
        if opcode & 0xFFF0 == 0x00D0:
            return InstructionId.SCROLL_UP
        if opcode & 0xF0FF == 0xF001:
            return InstructionId.PLANE_SELECT
        if opcode == 0xF002:
            return InstructionId.AUDIO_LOAD
        if opcode & 0xF0FF == 0xF03A:
            return InstructionId.AUDIO_PITCH
        return super()._decode_id(opcode)

    def decode_long(self, address: int, immediate: int) -> XOChipInstruction:
        """Decode the four-byte XO-CHIP F000 NNNN instruction.

        @param address
            Address of the four-byte instruction.

        @param immediate
            16-bit immediate value following the F000 opcode.

        @return
            Decoded XO-CHIP long instruction.
        """
        return XOChipInstruction(
            address=address & WORD_MASK,
            opcode=0xF000,
            id=InstructionId.LD_I_LONG,
            x=0,
            y=0,
            n=0,
            nn=0,
            nnn=0,
            immediate=immediate & WORD_MASK
        )

    @staticmethod
    def _skip_next_instruction(machine: InstructionExecutionContext) -> None:
        """Skip the next two-byte or four-byte instruction.

        @param machine
            Machine whose program counter is advanced.
        """
        address = machine.registers.pc
        opcode = (machine.memory.read_byte(address) << 8) | machine.memory.read_byte(address + 1)
        machine.registers.pc += 4 if opcode == 0xF000 else 2

    def _execute_se_byte(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Skip when Vx equals the immediate byte.

        @param machine
            Machine whose state is evaluated and updated.

        @param instruction
            Decoded conditional-skip instruction.

        @return
            Instruction execution result.
        """
        if machine.registers[instruction.x] == instruction.nn:
            self._skip_next_instruction(machine)
        return StepResult()

    def _execute_sne_byte(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Skip when Vx differs from the immediate byte.

        @param machine
            Machine whose state is evaluated and updated.

        @param instruction
            Decoded conditional-skip instruction.

        @return
            Instruction execution result.
        """
        if machine.registers[instruction.x] != instruction.nn:
            self._skip_next_instruction(machine)
        return StepResult()

    def _execute_se_register(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Skip when Vx equals Vy.

        @param machine
            Machine whose state is evaluated and updated.

        @param instruction
            Decoded conditional-skip instruction.

        @return
            Instruction execution result.
        """
        if instruction.n != 0:
            raise NotImplementedError(f"Opcode {instruction.opcode:04X} is not implemented.")
        if machine.registers[instruction.x] == machine.registers[instruction.y]:
            self._skip_next_instruction(machine)
        return StepResult()

    def _execute_sne_register(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Skip when Vx differs from Vy.

        @param machine
            Machine whose state is evaluated and updated.

        @param instruction
            Decoded conditional-skip instruction.

        @return
            Instruction execution result.
        """
        if machine.registers[instruction.x] != machine.registers[instruction.y]:
            self._skip_next_instruction(machine)
        return StepResult()

    def _execute_skp(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Skip when the key in Vx is pressed.

        @param machine
            Machine whose state is evaluated and updated.

        @param instruction
            Decoded conditional-skip instruction.

        @return
            Instruction execution result.
        """
        if machine.keyboard.is_pressed(machine.registers[instruction.x]):
            self._skip_next_instruction(machine)
        return StepResult()

    def _execute_sknp(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Skip when the key in Vx is not pressed.

        @param machine
            Machine whose state is evaluated and updated.

        @param instruction
            Decoded conditional-skip instruction.

        @return
            Instruction execution result.
        """
        if not machine.keyboard.is_pressed(machine.registers[instruction.x]):
            self._skip_next_instruction(machine)
        return StepResult()

    def _execute_ld_i_long(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Load the 16-bit immediate from an XO-CHIP long instruction into I.

        @param machine
            Machine whose index register is updated.

        @param instruction
            Decoded four-byte XO-CHIP instruction.

        @return
            Instruction execution result.
        """
        if not isinstance(instruction, XOChipInstruction):
            raise TypeError("LD_I_LONG requires an XOChipInstruction.")
        machine.registers.i = instruction.immediate
        return StepResult()


    def _execute_ld_i_vx_range(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Store Vx through Vy in memory starting at I, preserving I.

        The register range is traversed in the direction specified by the
        operands, including descending ranges.

        @param machine
            Machine whose memory is updated.

        @param instruction
            Decoded register-range store instruction.

        @return
            Instruction execution result including the affected memory range.
        """
        step = 1 if instruction.x <= instruction.y else -1
        registers = range(instruction.x, instruction.y + step, step)
        for offset, register in enumerate(registers):
            machine.memory.write_byte(machine.registers.i + offset, machine.registers[register])
        length = abs(instruction.y - instruction.x) + 1
        return StepResult(memory_range=(machine.registers.i, machine.registers.i + length - 1))


    def _execute_ld_vx_range_i(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Load Vx through Vy from memory starting at I, preserving I.

        The register range is traversed in the direction specified by the
        operands, including descending ranges.

        @param machine
            Machine whose registers are updated.

        @param instruction
            Decoded register-range load instruction.

        @return
            Instruction execution result.
        """
        step = 1 if instruction.x <= instruction.y else -1
        registers = range(instruction.x, instruction.y + step, step)
        for offset, register in enumerate(registers):
            value = machine.memory.read_byte(machine.registers.i + offset)
            machine.registers.write_register(register, value)
        return StepResult()

    @staticmethod
    def _format_ld_i_long(instruction: Instruction) -> str:
        if not isinstance(instruction, XOChipInstruction):
            raise TypeError("LD_I_LONG requires an XOChipInstruction.")
        return f"LD I, #{instruction.immediate:04X}"


    @staticmethod
    def _format_ld_i_vx_range(instruction: Instruction) -> str:
        return f"SAVE V{instruction.x:X}-V{instruction.y:X}"


    @staticmethod
    def _format_ld_vx_range_i(instruction: Instruction) -> str:
        return f"LOAD V{instruction.x:X}-V{instruction.y:X}"


    def analyze(self, instruction: Instruction) -> InstructionAnalysis:
        """Account for the four-byte length of the XO-CHIP long instruction.

        @param instruction
            Decoded instruction to analyze.

        @return
            Static control-flow information.
        """
        if instruction.id is InstructionId.LD_I_LONG:
            return InstructionAnalysis(
                control_flow=ControlFlow.NEXT,
                targets=((instruction.address + 4) & WORD_MASK,),
                is_code=True
            )
        return super().analyze(instruction)

    @staticmethod
    def _get_xochip_framebuffer(machine: InstructionExecutionContext) -> XOChipFramebuffer:
        """Return the XO-CHIP framebuffer used by the execution context.

        @param machine
            Machine executing the display instruction.

        @return
            XO-CHIP two-plane framebuffer.
        """
        framebuffer = machine.framebuffer
        if not isinstance(framebuffer, XOChipFramebuffer):
            raise TypeError("XO-CHIP display instructions require XOChipFramebuffer.")
        return framebuffer


    def _execute_plane_select(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Select the drawing planes using the instruction's X nibble.

        @param machine
            Machine whose drawing-plane selection is updated.

        @param instruction
            Decoded FN01 instruction.

        @return
            Instruction execution result.
        """
        self._get_xochip_framebuffer(machine).set_plane_mask(instruction.x)
        return StepResult()


    def _execute_scroll_up(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Scroll the selected planes upward without wrapping.

        @param machine
            Machine whose selected display planes are scrolled.

        @param instruction
            Decoded 00DN instruction.

        @return
            Instruction execution result.
        """
        self._get_xochip_framebuffer(machine).scroll_up(instruction.n)
        return StepResult(display_changed=True)


    def _draw_selected_planes( self, machine: InstructionExecutionContext, instruction: Instruction, height: int, sprite_width: int) -> StepResult:
        """Draw the sprite data into each selected plane.

        When both planes are selected, the sprite for plane two follows the
        complete sprite data for plane one in memory.

        @param machine
            Machine whose framebuffer is modified.

        @param instruction
            Decoded draw instruction.

        @param height
            Number of sprite rows.

        @param sprite_width
            Sprite width in pixels, either 8 or 16.

        @return
            Instruction execution result.
        """
        framebuffer = self._get_xochip_framebuffer(machine)
        bytes_per_row = sprite_width // 8
        sprite_size = height * bytes_per_row
        x = machine.registers[instruction.x]
        y = machine.registers[instruction.y]
        collision = False
        plane_offset = 0
        for plane in range(2):
            if not framebuffer.plane_mask & (1 << plane):
                continue
            for row in range(height):
                sprite_address = machine.registers.i + plane_offset + row * bytes_per_row
                sprite = machine.memory.read_byte(sprite_address)
                if bytes_per_row == 2:
                    sprite = (sprite << 8) | machine.memory.read_byte(sprite_address + 1)
                for bit in range(sprite_width):
                    if sprite & (1 << (sprite_width - bit - 1)):
                        collision |= framebuffer.xor_plane_pixel(plane, x + bit, y + row)
            plane_offset += sprite_size
        machine.registers.write_register(0xF, 1 if collision else 0)
        return StepResult(display_changed=True)


    def _execute_drw(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Draw an 8-pixel-wide sprite into the selected XO-CHIP planes.

        @param machine
            Machine whose framebuffer is modified.

        @param instruction
            Decoded DXYN instruction.

        @return
            Instruction execution result.
        """
        return self._draw_selected_planes(machine, instruction, instruction.n, 8)


    def _execute_drw_16(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Draw a 16-row sprite using the active Super-CHIP resolution.

        In low-resolution mode the sprite is 8x16. In high-resolution mode
        the sprite is 16x16.

        @param machine
            Machine whose framebuffer is modified.

        @param instruction
            Decoded DXY0 instruction.

        @return
            Instruction execution result.
        """
        width = 8 if machine.framebuffer.width == DISPLAY_WIDTH else 16
        return self._draw_selected_planes(machine, instruction, 16, width)


    @staticmethod
    def _format_scroll_up(instruction: Instruction) -> str:
        """Format the XO-CHIP scroll-up instruction.

        @param instruction
            Decoded scroll-up instruction.

        @return
            Assembly-style instruction text.
        """
        return f"SCU {instruction.n:X}"


    @staticmethod
    def _format_plane_select(instruction: Instruction) -> str:
        """Format the XO-CHIP plane-selection instruction.

        @param instruction
            Decoded plane-selection instruction.

        @return
            Assembly-style instruction text.
        """
        return f"PLANE {instruction.x:X}"

    @staticmethod
    def _get_xochip_audio(machine: InstructionExecutionContext) -> XOChipAudio:
        """Return the XO-CHIP audio hardware component.

        @param machine
            Machine executing the audio instruction.

        @return
            XO-CHIP programmable audio hardware.
        """
        audio = machine.audio
        if not isinstance(audio, XOChipAudio):
            raise TypeError("XO-CHIP audio instructions require XOChipAudio.")
        return audio


    def _execute_audio_load(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Copy sixteen bytes from memory at I into the audio pattern buffer.

        @param machine
            Machine whose audio pattern buffer is updated.

        @param instruction
            Decoded F002 instruction.

        @return
            Instruction execution result.
        """
        pattern = bytes(
            machine.memory.read_byte(machine.registers.i + offset)
            for offset in range(XOChipAudio.PATTERN_SIZE)
        )
        self._get_xochip_audio(machine).load_pattern(pattern)
        return StepResult()


    def _execute_audio_pitch(self, machine: InstructionExecutionContext, instruction: Instruction) -> StepResult:
        """Set the XO-CHIP audio pitch from VX.
        @param machine
            Machine whose audio pitch register is updated.
        @param instruction
            Decoded FX3A instruction.
        @return
            Instruction execution result.
        """
        pitch = machine.registers[instruction.x]
        self._get_xochip_audio(machine).set_pitch(pitch)
        return StepResult()


    @staticmethod
    def _format_audio_load(instruction: Instruction) -> str:
        """Format the XO-CHIP audio pattern load instruction.
        @param instruction
            Decoded F002 instruction.
        @return
            Assembly-style instruction text.
        """
        return "AUDIO"


    @staticmethod
    def _format_audio_pitch(instruction: Instruction) -> str:
        """Format the XO-CHIP pitch instruction.
        @param instruction
            Decoded FX3A instruction.
        @return
            Assembly-style instruction text.
        """
        return f"PITCH V{instruction.x:X}"


    def assembler_address_limit(self) -> int:
        """Return the highest address available to the XO-CHIP assembler."""
        return WORD_MASK


    def assembler_mnemonics(self) -> frozenset[str]:
        """Return Super-CHIP 1.1 mnemonics plus XO-CHIP long-form instructions."""
        return super().assembler_mnemonics() | frozenset({
            "LDI",
            "PLANE",
            "AUDIO",
            "PITCH"
        })


    def create_assembler_instruction( self, mnemonic: str, operands: tuple[AssemblerOperand, ...]) -> AssemblerInstruction:
        """Create XO-CHIP-specific assembler instructions.

        @param mnemonic
            Assembly instruction mnemonic.

        @param operands
            Evaluated assembler operands.

        @return
            Architecture-specific assembler instruction.

        @exception ValueError
            If the mnemonic or operand combination is invalid.
        """
        name = mnemonic.upper()
        if name == "LDI":
            if len(operands) != 1 or operands[0].type is not AssemblerOperandType.ADDRESS:
                raise ValueError("LDI requires exactly one address operand.")
            immediate = operands[0].value
            if not 0 <= immediate <= WORD_MASK:
                raise ValueError("LDI address must be in the range 0x0000 to 0xFFFF.")
            return AssemblerInstruction( id=InstructionId.LD_I_LONG, immediate=immediate)
        if name == "PLANE":
            if len(operands) != 1 or operands[0].type is not AssemblerOperandType.VALUE:
                raise ValueError("PLANE requires exactly one plane-mask operand.")
            plane_mask = operands[0].value
            if not 0 <= plane_mask <= 3:
                raise ValueError("PLANE mask must be in the range 0 to 3.")
            return AssemblerInstruction(
                id=InstructionId.PLANE_SELECT,
                x=plane_mask
            )
        if name == "AUDIO":
            if operands:
                raise ValueError("AUDIO does not accept operands.")
            return AssemblerInstruction(id=InstructionId.AUDIO_LOAD)
        if name == "PITCH":
            if len(operands) != 1 or operands[0].type is not AssemblerOperandType.REGISTER:
                raise ValueError("PITCH requires exactly one register operand.")
            return AssemblerInstruction(id=InstructionId.AUDIO_PITCH, x=operands[0].value)
        return super().create_assembler_instruction(name, operands)


    def assembler_operand_signatures( self, mnemonic: str, operand_count: int) -> tuple[tuple[AssemblerOperandType, ...], ...]:
        """Describe valid operand types for XO-CHIP instructions.

        @param mnemonic
            Assembly instruction mnemonic.

        @param operand_count
            Number of supplied operands.

        @return
            Valid operand signatures.
        """
        if mnemonic.upper() == "LDI":
            if operand_count == 1:
                return ((AssemblerOperandType.ADDRESS,),)
            return ()
        if mnemonic.upper() == "PLANE":
            if operand_count == 1:
                return ((AssemblerOperandType.VALUE,),)
            return ()
        if mnemonic.upper() == "AUDIO":
            return ((),) if operand_count == 0 else ()
        if mnemonic.upper() == "PITCH":
            if operand_count == 1:
                return ((AssemblerOperandType.REGISTER,),)
            return ()
        return super().assembler_operand_signatures(mnemonic, operand_count)


    def assembler_instruction_size(self, mnemonic: str, operand_count: int) -> int:
        """Return the encoded size of XO-CHIP assembler instructions.

        @param mnemonic
            Assembly instruction mnemonic.

        @param operand_count
            Number of supplied operands.

        @return
            Instruction size in bytes, or zero for an invalid signature.
        """
        if mnemonic.upper() == "LDI":
            return 4 if operand_count == 1 else 0
        return super().assembler_instruction_size(mnemonic, operand_count)


    def instruction_size(self, instruction: AssemblerInstruction) -> int:
        """Return the encoded size of an assembler instruction.

        @param instruction
            Instruction whose encoded size is requested.

        @return
            Instruction size in bytes.
        """
        if instruction.id is InstructionId.LD_I_LONG:
            return 4
        return super().instruction_size(instruction)


    def encode(self, instruction: AssemblerInstruction) -> int:
        """Encode XO-CHIP-specific assembler instructions.

        @param instruction
            Instruction to encode.

        @return
            Encoded instruction value.

        @exception ValueError
            If a required operand is missing or outside its valid range.
        """
        if instruction.id is InstructionId.LD_I_LONG:
            if instruction.immediate is None or not 0 <= instruction.immediate <= WORD_MASK:
                raise ValueError("LDI requires a 16-bit immediate address.")
            return 0xF0000000 | instruction.immediate
        if instruction.id is InstructionId.PLANE_SELECT:
            if instruction.x is None or not 0 <= instruction.x <= 3:
                raise ValueError("PLANE requires a plane mask in the range 0 to 3.")
            return 0xF001 | (instruction.x << 8)
        if instruction.id is InstructionId.AUDIO_LOAD:
            return 0xF002
        if instruction.id is InstructionId.AUDIO_PITCH:
            if instruction.x is None or not 0 <= instruction.x <= 0xF:
                raise ValueError("PITCH requires a register from V0 to VF.")
            return 0xF03A | (instruction.x << 8)
        return super().encode(instruction)

