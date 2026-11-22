"""
@file emulatorconfiguration.py

@brief Emulator runtime configuration.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum, StrEnum, auto  # we need the IntEnum for comparisons

from PyQt6.QtCore import (
    QSettings,  # TBD: think about this. Do I want Qt depedencies here?
)

from emulator.constants import DEFAULT_BEEPER_FREQUENCY


class EmulationMode(StrEnum):
    """Emulator architecture profile selected in the configuration dialog."""

    CLASSIC = "classic"
    SUPERCHIP_10 = "superchip-1.0"
    SUPERCHIP_11 = "superchip-1.1"
    SUPERCHIP_MODERN = "superchip-modern"
    SCHIPC = "schipc"
    XOCHIP = "xochip"


class TraceLevel(IntEnum):
    """
    @brief Amount of information written to the CHIP-8 execution trace.
    """
    BASIC   = auto()
    CHANGES = auto()
    FULL    = auto()


@dataclass(slots=True)
class EmulatorConfiguration:
    """
    @brief Emulator runtime configuration.
    """
    ###########################################################################
    # Audio
    ###########################################################################
    sound_enabled: bool                 = True
    sound_volume: int                   = 100
    beeper_frequency: int               = DEFAULT_BEEPER_FREQUENCY
    audio_output_device: str            = "default"
    available_audio_devices: list[str]  = field(default_factory=list)

    ###########################################################################
    # Emulation
    ###########################################################################
    emulation_mode: EmulationMode       = EmulationMode.CLASSIC

    ###########################################################################
    # Display
    ###########################################################################
    disable_display_updates: bool       = False

    ###########################################################################
    # Application Logging
    ###########################################################################
    logging_enabled: bool               = False
    logging_enabled_info: bool          = False
    logging_enabled_warning: bool       = False
    logging_enabled_error: bool         = False
    log_filename: str                   = ""
    function_trace_enabled: bool        = False

    ###########################################################################
    # Assembler settings
    ###########################################################################
    assembler_source_file: str          = ""
    assembler_rom_file: str             = ""
    assembler_listing_file: str         = ""
    assembler_include_path: str         = ""

    ###########################################################################
    # CHIP-8 Execution Trace
    ###########################################################################
    execution_trace_enabled: bool       = False
    trace_filename: str                 = ""
    trace_level: TraceLevel             = TraceLevel.BASIC

    def read_settings(self, settings: QSettings) -> None:
        """
        @brief Read the emulator configuration from persistent storage.

        @param settings
            QSettings instance.
        """
        self.sound_enabled = settings.value( "audio/sound_enabled", self.sound_enabled, bool)
        self.sound_volume = settings.value( "audio/volume", self.sound_volume, int)
        self.beeper_frequency = settings.value( "audio/frequency", self.beeper_frequency, int)
        self.audio_output_device = settings.value( "audio/output_device", self.audio_output_device, str)
        self.logging_enabled = settings.value( "logging/enabled", self.logging_enabled, bool)
        self.logging_enabled_info = settings.value( "logging/info", self.logging_enabled_info, bool)
        self.logging_enabled_warning = settings.value( "logging/warning", self.logging_enabled_warning, bool)
        self.disable_display_updates = settings.value( "display/disable_updates", self.disable_display_updates, bool)
        stored_mode = settings.value("emulation/mode", self.emulation_mode.value, str)
        try:
            selected_mode = EmulationMode(stored_mode)
        except ValueError:
            selected_mode = EmulationMode.CLASSIC
        self.emulation_mode = (
            selected_mode
            if selected_mode in {
                EmulationMode.CLASSIC,
                EmulationMode.SUPERCHIP_10,
                EmulationMode.SUPERCHIP_11,
                EmulationMode.SUPERCHIP_MODERN,
                EmulationMode.SCHIPC,
                EmulationMode.XOCHIP,
            }
            else EmulationMode.CLASSIC
        )
        self.assembler_source_file  = settings.value( "assembler/source_file", self.assembler_source_file, str)
        self.assembler_rom_file     = settings.value( "assembler/rom_file", self.assembler_rom_file, str)
        self.assembler_listing_file = settings.value( "assembler/listing_file", self.assembler_listing_file, str)
        self.assembler_include_path = settings.value( "assembler/include_path", self.assembler_include_path, str)

    def write_settings(self, settings: QSettings) -> None:
        """
        @brief Write the emulator configuration to persistent storage.

        @param settings
            QSettings instance.
        """
        settings.setValue( "audio/sound_enabled", self.sound_enabled)
        settings.setValue( "audio/volume", self.sound_volume)
        settings.setValue( "audio/frequency", self.beeper_frequency)
        settings.setValue( "audio/output_device", self.audio_output_device)
        settings.setValue( "logging/enabled", self.logging_enabled)
        settings.setValue( "logging/info", self.logging_enabled_info)
        settings.setValue( "logging/warning", self.logging_enabled_warning)
        settings.setValue( "display/disable_updates", self.disable_display_updates)
        settings.setValue("emulation/mode", self.emulation_mode.value)
        settings.setValue("assembler/source_file", self.assembler_source_file)
        settings.setValue("assembler/rom_file", self.assembler_rom_file)
        settings.setValue("assembler/listing_file", self.assembler_listing_file)
        settings.setValue("assembler/include_path", self.assembler_include_path)
        settings.sync()
