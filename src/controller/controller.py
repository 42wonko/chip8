"""
@file controller.py

@brief Application controller.

@details
The Chip8Controller coordinates the graphical user interface and the
emulator core. It is the only component that is allowed to communicate
with both.

Responsibilities
----------------
- Create and own the GUI.
- Create and own the emulator.
- Handle user commands.
- Keep the GUI synchronized with the emulator.

Non-responsibilities
--------------------
- Execute CHIP-8 instructions.
- Store hardware state.
- Decode instructions.

@author
Michael Dlubatz

@copyright
MIT License
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QPoint, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QInputDialog,
    QMenu,
    QMessageBox,
)

from assembler.assembler import Assembler
from assembler.classicparser import ClassicParser
from assembler.includeprocessor import IncludeError, IncludeProcessor
from assembler.options import AssemblyOptions
from assembler.target import Target
from assembler.target_selector import TargetSelectionError, TargetSelector
from audio.beeper import Beeper
from chip8.debugger import Debugger
from chip8.isa.classicisa import ClassicInstructionSetArchitecture
from chip8.isa.isa import InstructionSetArchitecture
from chip8.isa.schipcisa import SCHIPCInstructionSetArchitecture
from chip8.isa.superchip10isa import SuperChip10InstructionSetArchitecture
from chip8.isa.superchip11isa import SuperChip11InstructionSetArchitecture
from chip8.isa.superchipmodernisa import SuperChipModernInstructionSetArchitecture
from chip8.isa.xochipisa import XOChipInstructionSetArchitecture
from chip8.settingsmanager import SettingsManager
from controller.applicationlogreporter import ApplicationLogReporter
from controller.codeanalysis import CodeAnalysis
from controller.diagnostic import DiagnosticSource, format_severity, format_source
from controller.diagnostics import AssemblerDiagnostics, Diagnostics
from controller.emulatorconfiguration import EmulationMode, EmulatorConfiguration
from controller.keyboardmap import KeyboardMap
from controller.logging import LogManager
from controller.romsearch import find_byte_sequences
from emulator.chip8machine import Chip8Machine
from emulator.constants import DEFAULT_CPU_FREQUENCY, PROGRAM_START, TIMER_FREQUENCY
from emulator.stepresult import StepResult
from emulator.xochipmachine import XOChipMachine
from gui.codetablemodel import CodeTableModel
from gui.keyboarddialog import KeyboardDialog
from gui.mainwindow import MainWindow
from gui.memorytablemodel import MemoryTableModel


class Chip8Controller:
    """
    @brief Central application controller.
    """

    def __init__(self) -> None:
        """
        @brief Construct the controller.
        """
        self._running                               = False
        self._stopped_on_breakpoint                 = False
        self._debugger                              = Debugger()
        self._configuration                         = EmulatorConfiguration()
        self._settings_manager                      = SettingsManager()
        self._settings_manager.load_configuration(self._configuration)
        self._debugger.read_settings( self._settings_manager.settings())
        self._diagnostics                           = Diagnostics()
        self._diagnostics_reporter                  = self._diagnostics.reporter( DiagnosticSource.CONTROLLER)
        self._assembler_diagnostics                 = AssemblerDiagnostics()
        self._target_selector                       = TargetSelector()
        self._log_manager                           = LogManager()
        self._log_manager.configure(self._configuration)
        self._logger: ApplicationLogReporter        = ( self._log_manager.application_logger( DiagnosticSource.CONTROLLER))
        self._current_rom: Path | None              = None
        self._current_rom_data: bytes | None        = None
        self._assembler_source_file: Path | None    = None
        self._assembler_rom_file: Path | None       =  None
        self._assembler_listing_file: Path | None   = None
        self._cpu_frequency                         = DEFAULT_CPU_FREQUENCY     # has to be before mainwindow!
        self._main_window                           = MainWindow(self)
        self._main_window.breakpoint_toggled.connect( self._toggle_breakpoint)
#        self._machine                               = Chip8Machine(self._diagnostics.reporter(DiagnosticSource.EMULATOR), self._log_manager.application_logger(DiagnosticSource.EMULATOR), self._log_manager.execution_trace_reporter())
#        self._isa                                   = self._create_emulator_isa(self._configuration.emulation_mode)
#        self._machine.set_isa(self._isa)
        self._isa                                   = self._create_emulator_isa(self._configuration.emulation_mode)
        self._machine                               = self._create_machine(self._configuration.emulation_mode)
        self._machine.set_isa(self._isa)
        assembler_isa                               = ClassicInstructionSetArchitecture()           # Chip8Machine and the assembler use different instances of the ISA
        assembler_parser                            = ClassicParser(assembler_isa)
        self._assembler                             = Assembler( self._assembler_diagnostics.reporter(), assembler_isa, assembler_parser,)
        self._log_manager.set_isa(self._isa)
#        self._main_window.display.set_framebuffer(self._machine.framebuffer.pixels())
        self._main_window.display.set_framebuffer(self._machine.framebuffer.display_pixels())
        self._main_window.config_dialog.test_sound_requested.connect( self._test_sound)
        self._main_window.code_context_menu_requested.connect( self._show_code_context_menu)
        self._main_window.rom_byte_search_requested.connect(self.search_rom_bytes)
        self._main_window.assembler_dialog.set_assembler(self._assembler)
        self._main_window.assembler_dialog.set_diagnostics(self._assembler_diagnostics)
        self._cpu_timer = QTimer()
        self._cpu_timer.timeout.connect(self._cpu_tick)
        self._hardware_timer = QTimer()
        self._hardware_timer.timeout.connect(self._timer_tick)
        self._beeper = Beeper(self._diagnostics.reporter(DiagnosticSource.AUDIO))
        self._beeper.configuration = self._configuration
        self._sync_audio_configuration()
        self._keyboard_map = KeyboardMap()
        self._keyboard_map.read_settings( self._settings_manager.settings())
        self._memory_model = MemoryTableModel()
        self._main_window.set_memory_model(self._memory_model)
        self._memory_model.set_memory(self._machine.memory)
        self._code_analysis = CodeAnalysis( self._machine.memory, self._diagnostics.reporter(DiagnosticSource.ANALYZER), self._log_manager.application_logger( DiagnosticSource.ANALYZER), self._isa)
        self._code_model = CodeTableModel()
        self._main_window.set_code_model(self._code_model)
        self._code_model.set_analysis(self._code_analysis)
        self._code_model.set_debugger(self._debugger)
        self._code_analysis.rebuild()
        self._update_diagnostics_view()
        self._code_model.refresh()
        application = QApplication.instance()
        assert application is not None
        application.aboutToQuit.connect(self.save_settings)
        settings = self._settings_manager.settings()
        last_rom = settings.value("recent/last_rom")
        if isinstance(last_rom, str):
            rom = Path(last_rom)
            if rom.exists():
                self._load_rom(rom)
            else:
                settings.remove("recent/last_rom")

    ###########################################################################
    # Read-only properties
    ###########################################################################
    @property
    def machine(self) -> Chip8Machine:
        return self._machine


    @property
    def main_window(self) -> MainWindow:
        return self._main_window


    @property
    def running(self) -> bool:
        return self._running


    @property
    def current_rom(self) -> Path | None:
        return self._current_rom


    @property
    def assembler_source_file(self) -> Path | None:
        """
        @brief Current assembler source file.
        """
        return self._assembler_source_file


    @property
    def assembler_rom_file(self) -> Path | None:
        """
        @brief Current assembler ROM output file.
        """
        return self._assembler_rom_file


    @property
    def assembler_listing_file(self) -> Path | None:
        """
        @brief Current assembler listing output file.
        """
        return self._assembler_listing_file


    @property
    def assembler_include_path(self) -> str:
        """
        @brief Configured assembler include directory.

        @return
            Configured include directory.
        """
        return self._configuration.assembler_include_path


    @assembler_include_path.setter
    def assembler_include_path(self, path: str) -> None:
        """
        @brief Set the assembler include directory.

        @param path
            Include directory.
        """
        self._configuration.assembler_include_path = path


    @property
    def cpu_frequency(self) -> int:
        """
        @brief Current CPU clock frequency in Hz.
        """
        return self._cpu_frequency


    @property
    def debugger(self) -> Debugger:
        return self._debugger


    ###########################################################################
    # Window handling
    ###########################################################################
    def show_main_window(self) -> None:
        """
        @brief Show the main application window.
        """
        self._main_window.restore_settings()
        self._main_window.show()


    ###########################################################################
    # File operations
    ###########################################################################
    def load_rom(self) -> None:
        """
        @brief Load a CHIP-8 ROM.
        """
        self._logger.enter("load_rom")
        filename, _ = QFileDialog.getOpenFileName(
            self._main_window,
            "Open CHIP-8 ROM",
            "",
            "CHIP-8 ROM (*.ch8 *.rom *.bin);;All files (*)"
        )

        if not filename:
            self._logger.leave("load_rom")
            return
        self._load_rom(Path(filename))


    def search_rom_bytes(self) -> None:
        """Search the currently loaded ROM for a hexadecimal byte sequence."""
        if self._current_rom_data is None:
            QMessageBox.information(
                self._main_window,
                "Search ROM Bytes",
                "Load a ROM before searching for bytes.",
            )
            return

        text, accepted = QInputDialog.getText(
            self._main_window,
            "Search ROM Bytes",
            "Enter hexadecimal bytes separated by spaces (for example: A2 30 00 E0):",
        )
        if not accepted:
            return

        tokens = text.split()
        try:
            if not tokens:
                raise ValueError
            digits = [
                token[2:] if token.lower().startswith("0x") else token
                for token in tokens
            ]
            if any(
                len(token) != 2
                or any(character not in "0123456789abcdefABCDEF" for character in token)
                for token in digits
            ):
                raise ValueError
            needle = bytes(int(token, 16) for token in digits)
        except ValueError:
            QMessageBox.warning(
                self._main_window,
                "Invalid Byte Sequence",
                "Enter one or more bytes as two hexadecimal digits each, separated by spaces.",
            )
            return

        offsets = find_byte_sequences(self._current_rom_data, needle)
        if not offsets:
            QMessageBox.information(
                self._main_window,
                "Search ROM Bytes",
                "The byte sequence was not found in the loaded ROM.",
            )
            return

        addresses = [PROGRAM_START + offset for offset in offsets]
        choices = [f"0x{address:03X}" for address in addresses]
        if len(choices) == 1:
            selected = choices[0]
        else:
            selected, accepted = QInputDialog.getItem(
                self._main_window,
                "ROM Search Results",
                f"Found {len(choices)} matches. Select an address:",
                choices,
                0,
                False,
            )
            if not accepted:
                return

        address = int(selected, 16)
        self._memory_model.refresh_range(address, address + len(needle) - 1)
        self._diagnostics_reporter.info(
            f"Found byte sequence at address 0x{address:03X}."
        )


    def reload_rom(self) -> None:
        """
        @brief Reload the currently loaded ROM.
        """
        self._logger.enter("reload_rom")
        if self._current_rom_data is None:
            self._logger.leave("reload_rom")
            return
        self.reset()
        if self._current_rom is not None:
            self._main_window.show_status_message( f"Reloaded {self._current_rom.name}")
            self._diagnostics_reporter.info( f"Reloaded ROM file '{self._current_rom.name}'.")
            self._logger.info(f"Reloaded ROM '{self._current_rom.name}'.")
        self._logger.leave("reload_rom")


    def save_settings(self) -> None:
        """
        @brief Save persistent application settings.
        """
        self._main_window.save_settings()
        self._settings_manager.save_configuration( self._configuration)
        self._keyboard_map.write_settings( self._settings_manager.settings())
        self._debugger.write_settings( self._settings_manager.settings())


    def run_assembled_source(self) -> bool:
        """
        @brief Load and run the most recently assembled ROM.

        @return
            True if the ROM was loaded and execution was started.
        """
        if self._assembler_rom_file is None:
            return False
        if not self._load_rom(self._assembler_rom_file):
            return False
        self.run()
        return True


    def assembler_new(self) -> None:
        """
        @brief Start a new assembler source project.
        """
        self._assembler_source_file = None
        self._assembler_rom_file = None
        self._assembler_listing_file = None

        self._configuration.assembler_source_file = ""
        self._configuration.assembler_rom_file = ""
        self._configuration.assembler_listing_file = ""


    def load_assembler_source(self) -> str | None:
        """
        @brief Load an assembler source file.

        @return
            Source text, or None if the user cancelled or the file could
            not be loaded.
        """
        filename, _ = QFileDialog.getOpenFileName(
            self._main_window,
            "Open Assembly Source",
            "",
            "CHIP-8 Assembly (*.asm *.s);;All files (*)"
        )
        if not filename:
            return None
        path = Path(filename)
        diagnostics = self._assembler_diagnostics.reporter()
        diagnostics.info(f"Loading assembly source file '{path.name}'.")
        try:
            source = path.read_text(encoding="utf-8")
        except OSError as error:
            diagnostics.error(f"Unable to load assembly source '{path.name}': {error}")
            return None
        self._assembler_source_file = path
        self._assembler_rom_file = path.with_suffix(".ch8")
        self._assembler_listing_file = path.with_suffix(".lst")
        self._configuration.assembler_source_file = str(path)
        self._configuration.assembler_rom_file = str(self._assembler_rom_file)
        self._configuration.assembler_listing_file = str(self._assembler_listing_file)
        diagnostics.info(f"Assembly source file '{path.name}' loaded.")
        return source


    def save_assembler_source(self, source: str) -> bool:
        """
        @brief Save assembler source code.

        @param source
            Assembly source text.

        @return
            True if the source was saved successfully.
        """
        if self._assembler_source_file is None:
            filename, _ = QFileDialog.getSaveFileName(
                self._main_window,
                "Save Assembly Source",
                "",
                "CHIP-8 Assembly (*.asm *.s);;All files (*)"
            )
            if not filename:
                return False
            self._assembler_source_file = Path(filename)
            self._configuration.assembler_source_file = filename
            if self._assembler_rom_file is None:
                self._assembler_rom_file = ( self._assembler_source_file.with_suffix(".ch8"))
                self._configuration.assembler_rom_file = str( self._assembler_rom_file)
            if self._assembler_listing_file is None:
                self._assembler_listing_file = ( self._assembler_source_file.with_suffix(".lst"))
                self._configuration.assembler_listing_file = str( self._assembler_listing_file)
        diagnostics = self._assembler_diagnostics.reporter()
        diagnostics.info( f"Saving assembly source file '{self._assembler_source_file.name}'.")
        try:
            self._assembler_source_file.write_text( source, encoding="utf-8")
        except OSError as error:
            diagnostics.error( f"Unable to save assembly source '{self._assembler_source_file.name}': {error}")
            return False
        diagnostics.info( f"Assembly source file '{self._assembler_source_file.name}' saved.")
        return True

    def save_assembler_source_as(self, source: str) -> bool:
        """
        @brief Save assembler source to a user-selected filename.

        @param source
            Assembly source text.

        @return
            True if the source was saved successfully, otherwise False.
        """
        filename, _ = QFileDialog.getSaveFileName(
            self._main_window,
            "Save Assembly Source As",
            str(self._assembler_source_file.parent)
            if self._assembler_source_file is not None
            else "",
            "CHIP-8 Assembly (*.asm *.s);;All files (*)"
        )
        if not filename:
            return False
        source_file = Path(filename)
        diagnostics = self._assembler_diagnostics.reporter()
        diagnostics.info( f"Saving assembly source file '{source_file.name}'.")
        try:
            source_file.write_text(source, encoding="utf-8")
        except OSError as error:
#            QMessageBox.critical( self._main_window, "Save Assembly Source", f"Unable to save '{source_file}': {error}")
            diagnostics.error( f"Unable to save assembly source '{source_file.name}': {error}")
            return False
        self._assembler_source_file = source_file
        self._assembler_rom_file = source_file.with_suffix(".ch8")
        self._assembler_listing_file = source_file.with_suffix(".lst")
        self._configuration.assembler_source_file = str(source_file)
        self._configuration.assembler_rom_file = str( self._assembler_rom_file)
        self._configuration.assembler_listing_file = str( self._assembler_listing_file)
        diagnostics.info( f"Assembly source file '{source_file.name}' saved.")
        return True


    def ensure_assembler_source_file(self, source: str) -> bool:
        """
        @brief Ensure that an assembler source file exists.

        @param source
            Current assembly source text.

        @return
            True if a source file is available and has been saved.
        """
        return self.save_assembler_source(source)


    def assemble_source( self, source: str, target: Target | None, options: AssemblyOptions) -> bool:
        """
        @brief Assemble source code and write the requested output files.
        @param source
            Assembly source text.
        @param target
            Target architecture.
        @param options
            Assembler output options.
        @return
            True if assembly succeeded.
        """
        self._assembler_diagnostics.clear()
        diagnostics = self._assembler_diagnostics.reporter()
        if not self.ensure_assembler_source_file(source):
            return False
        expanded_source = source
        line_origins = None
        if IncludeProcessor.has_include_directives(source):
            if self._assembler_source_file is None:
                diagnostics.error( "Unable to resolve INCLUDE directive without a source file.")
                return False
            try:
                expanded = IncludeProcessor( self._configuration.assembler_include_path).expand(source, self._assembler_source_file)
            except IncludeError as error:
                diagnostics.error(str(error))
                return False
            expanded_source = expanded.source
            line_origins = expanded.line_origins
        try:
            selection = self._target_selector.select( expanded_source, target, line_origins)
        except TargetSelectionError as error:
            diagnostics.error(str(error))
            return False
        try:
            self._assembler = self._create_assembler(selection.target)
        except TargetSelectionError as error:
            diagnostics.error(str(error))
            return False
        self._main_window.assembler_dialog.set_assembler(self._assembler)
        result = self._assembler.assemble( expanded_source, options, line_origins, self._configuration.assembler_include_path)
        if not result.success:
            return False
        if result.binary_image:
            if self._assembler_rom_file is None:
                return False
            diagnostics.info( f"Saving ROM file '{self._assembler_rom_file.name}'.")
            try:
                self._assembler_rom_file.write_bytes(result.binary_image)
            except OSError as error:
                diagnostics.error( f"Unable to save assembler ROM " f"'{self._assembler_rom_file.name}': {error}")
                return False
            diagnostics.info( f"ROM file '{self._assembler_rom_file.name}' saved.")
        if result.listing is not None:
            if self._assembler_listing_file is None:
                return False
            diagnostics.info( f"Saving listing file '{self._assembler_listing_file.name}'.")
            try:
                self._assembler_listing_file.write_text( result.listing, encoding="utf-8")
            except OSError as error:
                diagnostics.error( f"Unable to save assembler listing " f"'{self._assembler_listing_file.name}': {error}")
                return False
            diagnostics.info( f"Listing file '{self._assembler_listing_file.name}' saved.")

        return True


    ###########################################################################
    # Emulator control
    ###########################################################################
    def set_cpu_frequency(self, frequency: int) -> None:
        """
        @brief Set the CPU clock frequency.

        @param frequency
            CPU clock frequency in Hz.
        """
        self._logger.enter("set_cpu_frequency")
        self._cpu_frequency = max(1, frequency)
        self._cpu_timer.setInterval(max(1, 1000 // self._cpu_frequency))
        self._diagnostics_reporter.info( f"CPU frequency set to {self._cpu_frequency} Hz.")
        self._logger.info( f"CPU frequency set to {self._cpu_frequency} Hz.")
        self._logger.leave("set_cpu_frequency")


    def run(self) -> None:
        """
        @brief Start continuous execution.
        """
        self._logger.enter("run")
        if self._running:
            self._logger.leave("run")
            return
        self._main_window.clear_code_selection()
        self._running = True
        if self._current_rom is not None:
            self._diagnostics_reporter.info( f"Running ROM file '{self._current_rom.name}'.")
        self._logger.info("Execution started.")
        self._cpu_timer.start(1000 // self._cpu_frequency)
        self._hardware_timer.start(1000 // TIMER_FREQUENCY)
        self._main_window.show_status_message("Running")
        self._logger.leave("run")


    def stop(self) -> None:
        """
        @brief Stop execution.
        """
        self._logger.enter("stop")
        if not self._running:
            self._logger.leave("stop")
            return
        self._running =False
        self._diagnostics_reporter.info("Execution stopped.")
        self._logger.info("Execution stopped.")
        self._cpu_timer.stop()
        self._hardware_timer.stop()
        self._main_window.show_status_message("Execution stopped")
        self._logger.leave("stop")


    def reset(self) -> None:
        """
        @brief Reset the virtual machine.
        @detail Resets the emulator an loads the current ROM if one is present.
        """
        self._log_manager.reset()
        self._logger.enter("reset")
        self.stop()
        self._machine.reset()
        self._diagnostics_reporter.info("Emulator reset.")
        rom = self._current_rom_data    # hack to make mypy happy
        if rom is not None:
            self._machine.load_rom(rom)
            self._code_analysis.set_rom_range( PROGRAM_START, PROGRAM_START + len(rom))
            self._code_analysis.clear_runtime_observations()
            self._code_analysis.rebuild()
            self._update_diagnostics_view()
            self._code_model.refresh()
            row = self._code_analysis.find_row( self._machine.registers.pc)
            if row is not None:
                self._main_window.scroll_code_to_row(row)

        self.update_gui()
        self._memory_model.clear_highlight()
        self._main_window.show_status_message("Yo  dude! We just re-spawned!.")
        self._logger.info("Emulator reset")


    def step(self) -> None:
        """
        @brief Execute exactly one CHIP-8 instruction.
        """
        self._logger.enter("step")
        if self._running:
            self._logger.leave("step")
            return
        self._main_window.clear_code_selection()
        self._execute_cycle()
        self._diagnostics_reporter.info("Single step.")
        self._logger.info("Single step")
        self._logger.leave("step")


    def run_to_address(self) -> None:
        """
        @brief Continue execution until the selected instruction is reached.
        """
        self._logger.enter("run_to_address")
        address = self._main_window.selected_code_address()
        if address is None:
            self._main_window.show_warning( "Run to Address", "Please select a target instruction in the code view.")
            self._logger.leave("run_to_address")
            return
        if address == self._machine.registers.pc:
            self._logger.leave("run_to_address")
            return
        self._debugger.set_temporary_breakpoint(address)
        self._code_model.refresh_address(address)
        self._diagnostics_reporter.info( f"Running to address 0x{address:03X}.")
        self.run()
        self._logger.leave("run_to_address")


    def step_over(self) -> None:
        """
        @brief Execute one instruction, stepping over subroutine calls.
        """
        self._logger.enter("step_over")
        if self._running:
            self._logger.leave("step_over")
            return
        pc = self._machine.registers.pc
        opcode = ( (self._machine.memory.read_byte(pc) << 8) | self._machine.memory.read_byte(pc + 1))
        if opcode & 0xF000 == 0x2000:
            instruction = self._isa.decode(pc, opcode)
            return_address = pc + instruction.length
            self._debugger.set_temporary_breakpoint(return_address)
            self._code_model.refresh_address(return_address)
            self._diagnostics_reporter.info(
                f"Stepping over call to 0x{instruction.nnn:03X}."
            )
            self.run()
            self._logger.info("Step over")
        else:
            self.step()
        self._logger.leave("step_over")


    def step_out(self) -> None:
        """
        @brief Continue execution until the current subroutine returns.
        """
        self._logger.enter("step_out")
        if self._running:
            self._logger.leave("step_out")
            return
        if self._machine.stack.empty():
            self._main_window.show_warning( "Step Out", "There is no active subroutine to return from.")
            self._logger.leave("step_out")
            return
        return_address = self._machine.stack.peek()
        self._debugger.set_temporary_breakpoint(return_address)
        self._code_model.refresh_address(return_address)
        self._diagnostics_reporter.info( f"Stepping out to address 0x{return_address:03X}.")
        self.run()
        self._logger.info( f"Step out to {return_address:04X}")
        self._logger.leave("step_out")


    def key_down(self, qt_key: int) -> None:
        chip8_key = self._keyboard_map.chip8_key(qt_key)
        if chip8_key is None:
            return
        self._machine.keyboard.press(chip8_key)


    def key_up(self, qt_key: int) -> None:
        chip8_key = self._keyboard_map.chip8_key(qt_key)
        if chip8_key is None:
            return
        self._machine.keyboard.release(chip8_key)

    def configure_keyboard(self) -> None:
        """
        @brief Open the keyboard configuration dialog.
        """
        self._logger.enter("configure_keyboard")
        dialog = KeyboardDialog(self._keyboard_map)
        dialog.exec()
        self._logger.info("Keyboard configuration updated.")
        self._logger.leave("configure_keyboard")


    def configure(self) -> None:
        """
        @brief Open the configuration dialog.
        """
        self._logger.enter("configure")
        dialog = self._main_window.config_dialog
        self._configuration.available_audio_devices = (self._beeper.enumerate_audio_devices())
        dialog.configuration = self._configuration
        if not self._main_window.configure():
            self._logger.leave("configure")
            return
        new_configuration = dialog.configuration
        architecture_changed = new_configuration.emulation_mode != self._configuration.emulation_mode
        self._configuration = new_configuration
        self._log_manager.configure(self._configuration)        # Reconfigure all subsystems.
        self._beeper.configuration = self._configuration
        if architecture_changed:
            rom_data = self._current_rom_data
            self._isa = self._create_emulator_isa(self._configuration.emulation_mode)
            self._machine = self._create_machine(self._configuration.emulation_mode)
            self._machine.set_isa(self._isa)
            self._main_window.display.set_framebuffer(self._machine.framebuffer.display_pixels())
            self._memory_model.set_memory(self._machine.memory)
            self._code_analysis.set_memory(self._machine.memory)
            self._code_analysis.set_isa(self._isa)
            self._log_manager.set_isa(self._isa)
            self._sync_audio_configuration()
            if rom_data is not None:
                maximum_size = len(self._machine.memory) - PROGRAM_START
                if len(rom_data) > maximum_size:
                    message = (
                        f"ROM '{self._current_rom.name if self._current_rom else ''}' is too large for the selected architecture "
                        f"({len(rom_data)} bytes; maximum {maximum_size} bytes)."
                    )
                    self._diagnostics_reporter.error(message)
                    self._logger.error(message)
                    self._current_rom = None
                    self._current_rom_data = None
                    self._main_window.set_rom_title(None)
                    self._settings_manager.settings().remove("recent/last_rom")
            self.reset()
            if self._current_rom_data is None:
                self._code_analysis.set_rom_range(PROGRAM_START, PROGRAM_START)
                self._code_analysis.clear_runtime_observations()
                self._code_analysis.rebuild()
                self._code_model.refresh()
                self._update_diagnostics_view()
        self._diagnostics_reporter.info("Emulator configuration updated.")
        self._logger.info("Emulator configuration updated")
        self._logger.leave("configure")


    def assembler(self) -> None:
        self._logger.enter("assembler")
        self._main_window.assemble()
        self._logger.leave("assembler")


    ###########################################################################
    # GUI synchronization
    ###########################################################################
    def update_gui(self, result: StepResult | None = None) -> None:
        """
        @brief Refresh all GUI widgets.

        @details
        Called after every executed CHIP-8 instruction.
        """
        self._update_diagnostics_view()
        if result is not None and result.display_changed:
            self._update_display()
        if self._configuration.disable_display_updates:
            return
        if result is not None and result.memory_range is not None:
            first, last = result.memory_range
            if first == last:
                self._memory_model.refresh_address(first)
            else:
                self._memory_model.refresh_range(first, last)
        self._update_register_view()
        self._update_code_view()

    ###########################################################################
    # Private helpers
    ###########################################################################

    def _create_machine(self, mode: EmulationMode) -> Chip8Machine:
        """Create the virtual machine for the selected emulation mode."""
        diagnostics = self._diagnostics.reporter(DiagnosticSource.EMULATOR)
        logger = self._log_manager.application_logger(DiagnosticSource.EMULATOR)
        tracer = self._log_manager.execution_trace_reporter()
        if mode is EmulationMode.XOCHIP:
            return XOChipMachine(diagnostics, logger, tracer)
        return Chip8Machine(diagnostics, logger, tracer)

    def _update_display(self) -> None:
        """
        @brief Refresh the display widget.
        """
#        self._main_window.display.set_framebuffer(self._machine.framebuffer.pixels())
        self._main_window.display.set_framebuffer(self._machine.framebuffer.display_pixels())

    def _update_register_view(self) -> None:
        """
        @brief Refresh all register displays.
        """
        registers = self._machine.registers
        timers = self._machine.timers
        for label, value in zip( self._main_window.register_labels, (registers[i] for i in range(16))):
            label.setText(f"{value:02X}")
        self._main_window.pcRegLabel.setText( f"{registers.pc:03X}")
        instruction = self._machine.peek_instruction()
        self._main_window.InstructionLabel.setText( f"{instruction.opcode:04X}")
        self._main_window.memRegLabel.setText( f"{registers.i:03X}")
        self._main_window.spRegLabel.setText( f"{registers.sp:X}")
        self._main_window.tdRegLabel.setText( f"{timers.delay_timer:02X}")
        self._main_window.tsRegLabel.setText( f"{timers.sound_timer:02X}")


    def _update_code_view(self) -> None:
        """
        @brief Highlight the current instruction in the debugger.
        """
        self._code_model.set_current_pc(self._machine.registers.pc)
        row = self._code_analysis.find_row(self._machine.registers.pc)
        if row is not None:
            self._main_window.scroll_code_to_row(row)


    def _execute_cycle(self) -> None:
        """
        @brief Execute one CHIP-8 instruction and perform all related updates.
        """
        temporary_breakpoint_hit = ( self._debugger.temporary_breakpoint == self._machine.registers.pc)
        if (not self._debugger.has_any_breakpoint(self._machine.registers.pc)) or self._stopped_on_breakpoint:
            self._stopped_on_breakpoint = False
            try:
                result = self._machine.execute_cycle()
                refresh_code = False
                if result.bnnn_target is not None:
                    instruction_address, target = result.bnnn_target
                    refresh_code = self._code_analysis.analyze_observed_bnnn_target(
                        instruction_address,
                        target,
                    )
                self.update_gui(result)
                if refresh_code:
                    self._code_model.refresh()
                    self._update_code_view()
                if result.terminated:
                    self.stop()
                    self._main_window.show_status_message("Program exited")
            except NotImplementedError:
                self.stop()
                self._diagnostics_reporter.error(f"Instruction @0x{self.machine.registers.pc-2:04X} Not implemented!")
                self.update_gui()
        else:
            self.stop()
            self._stopped_on_breakpoint = True
            if temporary_breakpoint_hit:
                self._code_model.refresh_address(self._machine.registers.pc)
                self._main_window.clear_code_selection()

    def _cpu_tick(self) -> None:
        """
        @brief Execute one CPU cycle.
        """
        self._execute_cycle()


    def _timer_tick(self) -> None:
        """
        @brief Update the CHIP-8 hardware timers.
        """
        self._machine.tick_timers()
        self._sync_audio_configuration()
        if self._machine.timers.sound_timer > 0:
            self._beeper.start()
            self._logger.info("Beeper On")
        else:
#            self._beeper.stop()
            self._logger.info("Beeper Off")
#        self.update_gui()
        if not self._configuration.disable_display_updates:
            self._update_register_view()


    def _update_diagnostics_view(self) -> None:
        """
        @brief Refresh the diagnostics list.
        """
#        self._logger.enter("_update_diagnostics_view")
        widget = self._main_window.diagnosticsListWidget
        widget.clear()
        for diagnostic in self._diagnostics:
            address = "---"
            if diagnostic.address is not None:
                address = f"{diagnostic.address:03X}"
            text = (
                f"{format_severity(diagnostic.severity):<3} "
                f"{format_source(diagnostic.source):<8} "
                f"{address} "
                f"{diagnostic.message}"
            )
            if diagnostic.count > 1:
                text += f" (x{diagnostic.count})"
            widget.addItem(text)
#        self._logger.leave("_update_diagnostics_view")

    def _test_sound(self, configuration: EmulatorConfiguration) -> None:
        """
        @brief Play a configuration test sound.
        """
        self._beeper.test(configuration)


    def _sync_audio_configuration(self) -> None:
        """Synchronize architecture-specific audio state with the beeper."""
        audio = self._machine.audio
        if audio is None:
            self._beeper.set_xochip_audio(None)
        else:
            self._beeper.set_xochip_audio(audio.pattern, audio.pitch)
        if self._machine.timers.sound_timer == 0 and self._beeper.is_playing:
            self._beeper.stop()


    def _load_rom(self, path: Path) -> bool:
        """
        @brief Load a CHIP-8 ROM from disk.

        @param path
            ROM file to load.

        @return
            True if the ROM was loaded successfully.
        """
        self._diagnostics_reporter.info( f"Loading ROM file '{path.name}'.")
        try:
            data = path.read_bytes()
        except (FileNotFoundError, PermissionError, IsADirectoryError, OSError) as error:
            self._logger.error(f"Failed to load ROM '{path}'.")
            self._diagnostics_reporter.error( f"Unable to load ROM '{path.name}': {error}")
            return False
        maximum_size = len(self._machine.memory) - PROGRAM_START
        if len(data) > maximum_size:
            message = (
                f"Unable to load ROM '{path.name}': "
                f"image size ({len(data)} bytes) exceeds "
                f"available memory ({maximum_size} bytes)."
            )
            self._diagnostics_reporter.error(message)
            self._logger.error(message)
            self._settings_manager.settings().remove("recent/last_rom")
            self._current_rom = None
            self._current_rom_data = None
            return False
        self._current_rom = path
        self._current_rom_data = data
        self._settings_manager.settings().setValue( "recent/last_rom", str(path))
        self._logger.info( f"Loaded ROM '{path.name}' ({len(data)} bytes)")
        self._diagnostics_reporter.info( f"ROM file '{path.name}' loaded.")
        self.reset()
        self._main_window.set_rom_title(path)
        self._main_window.show_status_message( f"Loaded {path.name}")
        return True


    def _toggle_breakpoint(self, address: int) -> None:
        """
        @brief Toggle the breakpoint at an address.

        @param address
            CHIP-8 instruction address.
        """
        self._debugger.toggle_breakpoint(address)
        if self._debugger.is_breakpoint_enabled(address):
            self._diagnostics_reporter.info( f"Breakpoint enabled at address 0x{address:03X}.")
        else:
            self._diagnostics_reporter.info( f"Breakpoint disabled at address 0x{address:03X}.")
        self._code_model.refresh_address(address)


    def _show_code_context_menu(self, row: int, position: QPoint) -> None:
        """
        @brief Show the code-row context menu.

        @param row
            Code analysis row.
        @param position
            Mouse position in viewport coordinates.
        """
        address = self._code_analysis.row(row).address
        menu = QMenu(self._main_window)
        set_pc_action = QAction(f"Set PC to 0x{address:03X}", menu)
        menu.addAction(set_pc_action)
        set_pc_action.setEnabled(not self._running)
        menu.addSeparator()
        set_action: QAction | None = None
        clear_action: QAction | None = None
        enable_action: QAction | None = None
        disable_action: QAction | None = None
        clear_all_action: QAction | None = None

        if self._debugger.is_breakpoint_enabled(address):
            disable_action = menu.addAction("Disable Breakpoint")
            clear_action = menu.addAction("Clear Breakpoint")
        elif self._debugger.is_breakpoint_disabled(address):
            enable_action = menu.addAction("Enable Breakpoint")
            clear_action = menu.addAction("Clear Breakpoint")
        else:
            set_action = menu.addAction("Set Breakpoint")
        if self._debugger.has_breakpoints():
            menu.addSeparator()
            clear_all_action = menu.addAction("Clear All Breakpoints")
        action = menu.exec( self._main_window.codeTableView.viewport().mapToGlobal(position))
        if action is None:
            return
        if action == set_pc_action:
            self._set_program_counter(address)
            return
        if action == set_action:
            self._debugger.set_breakpoint(address)
            self._diagnostics_reporter.info( f"Breakpoint set at address 0x{address:03X}.")
        elif action == clear_action:
            self._debugger.clear_breakpoint(address)
            self._diagnostics_reporter.info( f"Breakpoint cleared at address 0x{address:03X}.")
        elif action == enable_action:
            self._debugger.enable_breakpoint(address)
            self._diagnostics_reporter.info( f"Breakpoint enabled at address 0x{address:03X}.")
        elif action == disable_action:
            self._debugger.disable_breakpoint(address)
            self._diagnostics_reporter.info( f"Breakpoint disabled at address 0x{address:03X}.")
        elif action == clear_all_action:
            self._debugger.clear_all_breakpoints()
            self._diagnostics_reporter.info("All breakpoints cleared.")

        self._code_model.refresh()


    def _set_program_counter(self, address: int) -> None:
        """
        @brief Set the program counter to a selected code address.

        @param address
            Address of the instruction selected in the code view.
        """
        if self._running:
            return
        self._machine.registers.pc = address
        self._debugger.clear_temporary_breakpoint()
        self._stopped_on_breakpoint = False
        self._update_register_view()
        self._update_code_view()
        self._diagnostics_reporter.info(f"Program counter set to address 0x{address:03X}.")


    @staticmethod
    def _create_emulator_isa(mode: EmulationMode) -> InstructionSetArchitecture:
        """Create the ISA selected for emulator execution.

        The emulator profile is deliberately independent of the assembler
        target. Super-CHIP Modern and SCHIPC each have distinct behavior
        profiles extending the Super-CHIP 1.1 instruction set.
        """
        if mode is EmulationMode.CLASSIC:
            return ClassicInstructionSetArchitecture()
        if mode is EmulationMode.SUPERCHIP_10:
            return SuperChip10InstructionSetArchitecture()
        if mode is EmulationMode.SUPERCHIP_11:
            return SuperChip11InstructionSetArchitecture()
        if mode is EmulationMode.SUPERCHIP_MODERN:
            return SuperChipModernInstructionSetArchitecture()
        if mode is EmulationMode.SCHIPC:
            return SCHIPCInstructionSetArchitecture()
        if mode is EmulationMode.XOCHIP:
            return XOChipInstructionSetArchitecture()
        raise ValueError(f"Emulation mode '{mode.value}' is not implemented yet.")


    def _create_assembler(self, target: Target) -> Assembler:
        """
        @brief Create an assembler for the selected target architecture.

        @param target
            Target architecture selected for the assembly.

        @return
            Assembler configured for the selected target.

        @exception TargetSelectionError
            If the selected target is not supported by the controller.
        """
        if target is Target.COSMAC:
            isa = ClassicInstructionSetArchitecture()
        elif target is Target.SUPERCHIP_10:
            isa = SuperChip10InstructionSetArchitecture()
        elif target is Target.SUPERCHIP_11:
            isa = SuperChip11InstructionSetArchitecture()
        elif target is Target.SUPERCHIP_MODERN:
            isa = SuperChipModernInstructionSetArchitecture()
        elif target is Target.SCHIPC:
            isa = SCHIPCInstructionSetArchitecture()
        elif target is Target.XOCHIP:
            isa = XOChipInstructionSetArchitecture()
        else:
            raise TargetSelectionError(f"Unsupported target architecture '{target.value}'.")
        parser = ClassicParser(isa)
        return Assembler(self._assembler_diagnostics.reporter(), isa, parser)


