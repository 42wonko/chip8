# XO-CHIP Implementation Plan

## Agreed design decisions

The XO-CHIP implementation will extend the existing CHIP-8 architecture
while preserving the behavior and implementation of existing targets
wherever possible.

1.  **Long instructions:** Introduce a separate XO-CHIP instruction
    representation and an additional decoding path for four-byte
    instructions. Keep the existing instruction representation and
    two-byte decoding path unchanged.
2.  **Machine lifecycle:** Introduce a machine factory and centralize
    machine replacement in the controller. When replacing the machine,
    rebind all dependent components and views together.
3.  **Display representation:** Preserve the existing Boolean
    framebuffer interface and monochrome display path. Add an
    XO-specific display representation for the two planes and their four
    possible combined pixel values.

General principles: - Prefer inheritance for XO-specific hardware and
ISA implementations. - Do not modify existing instruction handlers
merely to accommodate XO-CHIP. - Generalize shared infrastructure only
where required and where the generalization benefits the architecture as
a whole. - Prefer composition over inheritance if inheritance would
introduce awkward coupling. - Keep existing target behavior and tests
unchanged wherever possible. - Do not introduce a generic plug-in or
hardware-abstraction framework.

## Proposed class structure

``` text
InstructionSetArchitecture
└── ClassicInstructionSetArchitecture
    └── SuperChip10InstructionSetArchitecture
        └── SuperChip11InstructionSetArchitecture
            └── XOChipInstructionSetArchitecture

Chip8Machine
├── Chip8Memory
├── Chip8Registers
├── Chip8Stack
└── Chip8Framebuffer

XOChipMachine
├── XOChipMemory
├── XOChipRegisters
├── XOChipStack (only if required)
└── XOChipFramebuffer

Instruction
└── XOChipInstruction (if needed for the long-instruction representation)

AssemblerInstruction
└── XOChipAssemblerInstruction (only if the existing operand model is insufficient)
```

## Implementation phases

### Phase 1 --- XO hardware foundation and machine construction

-   [ ] Add `XOChipMemory` derived from `Chip8Memory`.
    -   [ ] Support the 64 KiB address space.
    -   [ ] Override all capacity-dependent behavior, including
        validation, reset, ROM loading, `size()` and `__len__()`.
    -   [ ] Preserve the existing 4 KiB behavior of `Chip8Memory`.
-   [ ] Add `XOChipRegisters` derived from `Chip8Registers`.
    -   [ ] Support 16-bit I and PC values.
    -   [ ] Preserve 8-bit general-purpose registers V0--VF.
    -   [ ] Override `copy()` so copies retain XO register behavior and
        type.
-   [ ] Inspect stack semantics against the XO-CHIP specification.
    -   [ ] Determine whether the existing stack can be reused without
        modification.
    -   [ ] If required, add `XOChipStack` to support 16-bit return
        addresses.
    -   [ ] Verify overflow and underflow behavior before changing it.
-   [ ] Add protected component-construction methods to `Chip8Machine`.
    -   [ ] `_create_memory()`
    -   [ ] `_create_registers()`
    -   [ ] `_create_stack(registers)`
    -   [ ] `_create_framebuffer()`
    -   [ ] Keep the base implementations returning the existing
        component classes.
    -   [ ] Ensure constructor/reset dispatch does not call subclass
        behavior before subclass initialization is complete.
-   [ ] Add `XOChipMachine` derived from `Chip8Machine`.
    -   [ ] Override component-construction methods to create
        XO-specific components.
    -   [ ] Do not yet change instruction fetching or add XO instruction
        execution.
-   [ ] Add unit tests for XO memory, registers, stack (if specialized)
    and machine construction.
-   [ ] Run the complete existing test suite; verify Ruff and mypy
    remain clean.

### Phase 2 --- Long instruction representation, fetching and decoding

-   [ ] Define a separate representation for XO-CHIP long instructions.
-   [ ] Add an XO-specific decoding path for `F000 NNNN`.
-   [ ] Preserve the existing two-byte instruction decoding path.
-   [ ] Extend XO machine instruction fetching and peeking to support
    two- and four-byte instructions.
-   [ ] Define instruction-length behavior so the next instruction's
    size can be determined.
-   [ ] Handle conditional skips over both two-byte and four-byte
    instructions.
-   [ ] Add tests for fetch, peek, PC advancement, boundary conditions
    and conditional skips.
-   [ ] Add regression tests proving existing architectures still use
    two-byte instructions.

### Phase 3 --- XO-CHIP ISA instructions excluding display and audio

-   [ ] Add `XOChipInstructionSetArchitecture` derived from
    `SuperChip11InstructionSetArchitecture`.
-   [ ] Extend the existing handler mappings for XO-specific
    instructions.
-   [ ] Implement XO-specific instruction decoding, execution,
    formatting and static analysis.
-   [ ] Preserve inherited Classic CHIP-8 and Super-CHIP instruction
    behavior.
-   [ ] Verify instruction semantics against the XO-CHIP specification.
-   [ ] Add focused ISA and execution tests.

### Phase 4 --- Two display planes and GUI integration

-   [ ] Add `XOChipFramebuffer` derived from `Chip8Framebuffer`.
-   [ ] Implement two independently selectable display planes.
-   [ ] Implement plane-aware clear, draw, collision and scrolling
    behavior.
-   [ ] Preserve the existing Boolean `pixels()` behavior for existing
    framebuffers.
-   [ ] Introduce a separate XO display representation for the four
    combined plane values.
-   [ ] Extend `DisplayWidget` to render the XO representation while
    retaining its existing monochrome path.
-   [ ] Update the controller display-update path to supply the
    appropriate representation.
-   [ ] Add framebuffer and GUI tests for all plane combinations and
    drawing behavior.

### Phase 5 --- XO-CHIP audio

-   [ ] Inspect the existing `Beeper` and `AudioDevice` callback,
    synchronization and lifecycle behavior.
-   [ ] Add XO-specific audio pattern and pitch state.
-   [ ] Implement the 16-byte audio pattern behavior and programmable
    pitch.
-   [ ] Reuse existing output-stream and device management where
    practical.
-   [ ] Preserve the existing square-wave audio path for other
    architectures.
-   [ ] Add tests for pattern updates, pitch handling, playback state
    and safe interaction with the audio callback.

### Phase 6 --- Assembler, code analysis and debugger

-   [ ] Add `Target.XOCHIP` and XO-CHIP aliases to `TargetSelector`.
-   [ ] Add XO ISA construction to the assembler factory.
-   [ ] Reuse `ClassicParser` unless an XO-specific syntax requirement
    demonstrates otherwise.
-   [ ] Extend code generation with byte-oriented instruction emission.
    -   [ ] Retain the existing two-byte encoding behavior for current
        targets.
    -   [ ] Allow XO instructions to emit four bytes.
-   [ ] Ensure symbol collection uses the correct instruction sizes.
-   [ ] Extend code analysis to decode and account for variable-length
    instructions.
-   [ ] Update instruction data marking and control-flow return-address
    calculations.
-   [ ] Update debugger step-over and instruction-address calculations
    to use actual instruction lengths.
-   [ ] Update address formatting where three hexadecimal digits are
    currently assumed.
-   [ ] Add assembler, code-analysis and debugger tests for long
    instructions and 16-bit addresses.

### Phase 7 --- Configuration, controller integration and full regression

-   [ ] Add XO-CHIP to the emulator configuration model and validation.
-   [ ] Add XO-CHIP selection to the configuration dialog.
-   [ ] Add XO-CHIP to the assembler target selection UI.
-   [ ] Implement the machine factory and centralized machine
    replacement in the controller.
-   [ ] Rebind memory, framebuffer, code-analysis and GUI dependents
    when the machine changes.
-   [ ] Select the appropriate ISA and audio implementation for the
    active architecture.
-   [ ] Update the memory table model to derive its row count and
    refresh range from the attached memory size rather than assuming 256
    rows.
-   [ ] Add controller and GUI integration tests.
-   [ ] Run all existing and new unit tests.
-   [ ] Run Ruff and mypy.
-   [ ] Verify existing architectures retain their previous behavior.

## Cross-architecture regression requirements

The following behavior must remain unchanged for existing targets:

-   [ ] Existing instructions continue to fetch and execute as two-byte
    instructions.
-   [ ] Existing conditional skips continue to skip two bytes.
-   [ ] Existing memory remains 4 KiB.
-   [ ] Existing PC and I address masking remains 12-bit.
-   [ ] Existing general-purpose registers remain 8-bit.
-   [ ] Existing monochrome framebuffer behavior and Boolean pixel
    interface remain unchanged.
-   [ ] Existing square-wave audio behavior remains unchanged.
-   [ ] Existing assembler output remains byte-for-byte identical.
-   [ ] Existing debugger and code-analysis behavior remains unchanged
    for existing architectures.

## Implementation discipline

-   Work incrementally, one phase and a small set of related changes at
    a time.
-   Inspect the current source and tests before each change; do not
    assume APIs from older source snapshots.
-   Add new tests as separate test files where practical.
-   For existing code changes, keep the diff limited to the necessary
    methods and interfaces.
-   Run relevant focused tests after each change, then the full suite at
    phase boundaries.
-   Do not proceed to the next phase until the current phase's tests,
    Ruff and mypy checks are clean.
-   Keep the user informed of exact files and methods changed, and
    report test results only when actually executed.
