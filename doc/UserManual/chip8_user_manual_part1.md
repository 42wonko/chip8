# CHIP-8 Emulator User Manual

**Working draft --- Part 1: Main Window and Configuration**

This manual describes the application from the user's point of view. It
is based on the current application source and Qt Designer forms in
`src_tests_36.tar.bz2`. The first part documents the main window and the
configuration dialog. The assembler and architecture reference will be
added in later parts.

> **Draft note:** The application screenshots have not yet been added.
> The descriptions below refer to the controls and behavior present in
> the current source.

## 1. Main Window

The main window combines the emulated CHIP-8 display, processor state,
memory, code analysis, diagnostics, execution controls, and access to
the configuration and assembler.

The window title is **CHIP-8 Emulator**. When a ROM is loaded, its
filename is appended to the title.

### 1.1 Emulated display

The large display area at the upper left shows the current contents of
the emulated video framebuffer. Its dimensions and rendering depend on
the selected emulation profile. The display is refreshed when an
instruction changes the framebuffer.

The **Disable Display Updates** option in Configuration suppresses
routine GUI refreshes. It is intended for situations where continuously
updating the views is unnecessary; it does not disable the emulated
display hardware or stop instruction execution.

### 1.2 Registers

The **Registers** panel shows the sixteen general-purpose CHIP-8
registers:

-   `V0` through `VF` --- the sixteen 8-bit general-purpose registers.

Values are displayed in hexadecimal. The view is updated as the emulator
executes instructions, unless display updates have been disabled.

### 1.3 Status Registers

The **Status Registers** panel displays the main processor state:

  -----------------------------------------------------------------------
  Field                               Meaning
  ----------------------------------- -----------------------------------
  `PC`                                Program counter: address of the
                                      next instruction to execute.

  `Instruction`                       Opcode currently visible at the
                                      program counter.

  `Memory`                            The `I` index register, used by
                                      several CHIP-8 instructions to
                                      address memory.

  `SP`                                Stack pointer.

  `Delay Timer`                       Current delay-timer value.

  `Sound Timer`                       Current sound-timer value.
  -----------------------------------------------------------------------

Addresses and values are displayed in hexadecimal. The displayed
instruction is obtained by inspecting the opcode at the current program
counter.

### 1.4 Memory

The **Memory** table provides a read-only hexadecimal view of the
emulator's memory.

-   Each row represents a block of 16 bytes.
-   The column headings `00` through `0F` identify the byte offset
    within each row.
-   The row heading identifies the starting address of that row.
-   A memory location or range most recently written by the emulator is
    highlighted.
-   When the emulator writes to memory, the view scrolls to bring the
    affected address into view.

The table is intended for inspection; memory cannot be edited directly
in this view. The displayed memory size depends on the selected
architecture. In particular, XO-CHIP uses a larger memory space than the
original CHIP-8 profile.

### 1.5 Code

The **Code** table presents the code-analysis view of memory. It
contains these columns:

  Column             Meaning
  ------------------ -------------------------------------------
  `BP`               Breakpoint indicator.
  `Addr`             Address of the instruction or data row.
  `Bytes`            Raw instruction bytes, in hexadecimal.
  `Interpretation`   Disassembled interpretation of the bytes.
  `Status`           Code-analysis status for the row.

The row for the current program counter is highlighted, and the view
follows the current instruction during execution.

The `BP` column uses the following markers:

-   `●` --- enabled breakpoint.
-   `○` --- disabled breakpoint.
-   `►` --- temporary breakpoint used by a run-to operation.
-   Blank --- no breakpoint at that address.

Double-click a cell in the `BP` column to toggle the breakpoint at that
row's address. Double-clicking another column does not toggle a
breakpoint.

Right-clicking a code row opens the code-row context-menu workflow. The
available actions are provided by the debugger/controller layer.

The Code table is a code-analysis view, not a source editor. It displays
the analysis and disassembly generated for the loaded program and
observed execution.

### 1.6 Debug controls

The **Debug** group is checkable. Enable it to activate the debugger
controls.

  -----------------------------------------------------------------------
  Control                             Action
  ----------------------------------- -----------------------------------
  **Step In...**                      Execute one CHIP-8 instruction.

  **Step Over...**                    Execute the current instruction,
                                      treating a subroutine call as a
                                      unit where appropriate.

  **Step Out...**                     Continue until execution returns
                                      from the current subroutine.

  **Run To...**                       Run until the selected run-to
                                      address is reached.
  -----------------------------------------------------------------------

Use the Code table to inspect the current instruction and breakpoint
markers while debugging. The current program-counter row is highlighted
automatically.

### 1.7 Diagnostics

The **Diagnostics** list displays messages reported by the application,
including emulator and analysis messages.

Each entry shows:

-   a severity indicator;
-   the message source;
-   an address, when the message is associated with one;
-   the diagnostic message itself.

Repeated diagnostics may include a repetition count. Select one or more
entries and press **Ctrl+C** to copy their displayed text to the
clipboard.

Diagnostics are useful when investigating invalid or unsupported program
behavior, loading problems, and other conditions reported by the
emulator or its supporting tools.

### 1.8 Main execution controls

The lower control strip contains the primary emulator controls.

  -----------------------------------------------------------------------
  Control                             Action
  ----------------------------------- -----------------------------------
  **Load**                            Open a file chooser and load a
                                      CHIP-8 ROM. The file chooser
                                      filters for `.ch8`, `.rom`, and
                                      `.bin` files, with an option to
                                      show all files.

  **Run**                             Start or resume continuous
                                      execution.

  **Reset**                           Reset the emulated machine.

  **Keyboard**                        Open the keyboard-mapping
                                      configuration dialog.

  **Config**                          Open the application configuration
                                      dialog described in Chapter 2.

  **Assembler**                       Open the assembler window.
  -----------------------------------------------------------------------

The **Clock** slider controls the emulated CPU frequency. Its range is
1--1000 Hz. The numeric label beside it shows the selected frequency in
hertz.

The remaining execution controls are:

-   **Stop** --- stop continuous execution.
-   **Step** --- execute a single instruction.
-   **Continue** --- resume execution.

Use **Step** for instruction-by-instruction inspection. Use **Stop**
before changing the execution state manually or when a running program
needs to be paused.

### 1.9 Tools menu

The **Tools** menu contains **Search ROM Bytes...**.

This command searches the currently loaded ROM for a sequence of
hexadecimal bytes:

1.  Choose **Tools → Search ROM Bytes...**.
2.  Enter one or more bytes as two hexadecimal digits separated by
    spaces. An optional `0x` prefix is accepted for an individual byte.
3.  If the sequence occurs more than once, choose the address of the
    occurrence to inspect.
4.  The matching memory range is highlighted in the Memory view, and an
    informational diagnostic reports the address.

A ROM must be loaded before this command can be used. If no ROM is
loaded, the application reports that requirement. Invalid byte sequences
are rejected with an explanatory message.

### 1.10 Status bar and window layout

The status bar displays short application messages, such as the ready
state and ROM-related status messages.

The main-window size and Qt window state are saved and restored between
sessions. This includes the window geometry and the state of its
dockable/window-managed layout as represented by Qt.

## 2. Configuration

Open the configuration dialog with **Config** in the main window. The
dialog groups settings for the emulation profile, display, audio,
application logging, and CHIP-8 execution tracing.

The dialog applies changes when **OK** is accepted. Choosing **Cancel**
leaves the active configuration unchanged.

### 2.1 Emulation Mode

Choose one of the six available emulation profiles:

-   **Classic Chip8**
-   **Super Chip8 1.0**
-   **Super Chip8 1.1**
-   **Super Chip8 Modern**
-   **Super Chip8 C**
-   **XO Chip**

The selected profile determines which instruction-set implementation and
machine behavior the emulator uses. The profiles are described in detail
in the Architecture Reference chapter.

Changing the profile recreates the emulated machine and its
instruction-set implementation. The application then updates the
display, memory view, and code analysis for the selected profile. If a
ROM is already loaded and is too large for the newly selected
architecture, it cannot remain loaded; the application reports the
problem and clears the current ROM.

The **Base Address** field is displayed but disabled in the current
interface. It is not an editable setting.

### 2.2 Display

**Disable Display Updates** suppresses routine GUI refreshes of the
register, memory, and code views during execution. The emulator
continues to execute instructions. This option is useful when
view-refresh overhead is undesirable.

The display itself is still updated when the emulated framebuffer
changes; the setting is not an instruction-execution pause or a
display-hardware disable.

### 2.3 Audio

The **Audio** group is checkable. Uncheck the group to disable audio
output; check it to enable audio.

Its controls are:

  -----------------------------------------------------------------------
  Control                             Purpose
  ----------------------------------- -----------------------------------
  **Device**                          Select the audio output device. The
                                      list is populated from the audio
                                      devices available to the
                                      application. The field is editable.

  **Volume**                          Set the output volume as a
                                      percentage. The current percentage
                                      is shown beside the slider.

  **Frequency**                       Set the beeper frequency in hertz.
                                      The slider accepts values from 100
                                      Hz to 5000 Hz, and the selected
                                      value is shown beside it.

  **Play Test Sound**                 Request a test sound using the
                                      current audio settings.
  -----------------------------------------------------------------------

The selected frequency is the configured beeper frequency.
Architecture-specific audio behavior, including XO-CHIP audio, is
covered in the architecture documentation.

### 2.4 Application Logging

The **Application Logging** group is checkable. Enable it to write
application log messages to a file.

-   **Log File** specifies the destination file.
-   **Browse...** opens a file chooser to select the log file.
-   **Information**, **Warnings**, and **Errors** select which message
    severities are written.

The log file path must not be empty when application logging is enabled.
Its parent directory must already exist. If either condition is not met,
the dialog displays a warning and remains open so that the setting can
be corrected.

The interface notes that existing log files are not overwritten: new
messages are appended.

### 2.5 Function tracing

**Enable Execution Trace** enables function-level tracing. The tooltip
describes this as recording entry into and exit from selected emulator
functions.

This is distinct from the CHIP-8 instruction execution trace described
below. Function tracing is intended for diagnosing application/emulator
internals rather than examining only the guest program's
instruction-by-instruction state.

### 2.6 CHIP-8 Execution Trace

The **CHIP-8 Execution Trace** group is checkable. Enable it to record
information for each executed CHIP-8 instruction.

-   **Trace File** specifies the output file.
-   **Browse...** selects the trace-file path.
-   **Trace Level** controls how much machine-state information is
    recorded.

The available trace levels are:

  -----------------------------------------------------------------------
  Trace level                         Description
  ----------------------------------- -----------------------------------
  **Basic**                           Basic instruction trace
                                      information.

  **Register Changes**                Includes register changes
                                      associated with instruction
                                      execution.

  **Full Machine State**              Records the full machine state for
                                      each executed instruction.
  -----------------------------------------------------------------------

The trace filename must not be empty when execution tracing is enabled,
and its parent directory must already exist. If validation fails, the
dialog displays a warning and remains open.

The interface notes that existing trace files are not overwritten: new
trace output is appended.

### 2.7 Applying and retaining settings

Press **OK** to accept the configuration. The application reconfigures
the affected subsystems, including audio and logging. A change to the
emulation profile also rebuilds the machine and refreshes the views.

Press **Cancel** to discard changes made in the open dialog.

The application stores its configuration in persistent settings.
Settings include the selected emulation profile, audio configuration,
display-update option, logging options, execution-trace options, and
assembler file paths. The main-window geometry and state are stored
separately.

------------------------------------------------------------------------

## 3. Topics to be completed

The next parts of the manual will cover:

-   the keyboard configuration and key mapping;
-   the assembler window, source editing, assembly, diagnostics, and
    output files;
-   the supported architectures and their implemented differences;
-   debugger behavior, breakpoints, and code-analysis status;
-   assembler syntax, directives, expressions, and instruction
    reference;
-   troubleshooting and a quick-reference appendix.
