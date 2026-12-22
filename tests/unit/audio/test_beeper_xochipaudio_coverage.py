"""
Focused coverage tests for Beeper and XOChipAudio validation paths.
"""

import unittest
from unittest.mock import MagicMock, patch

from audio.beeper import Beeper
from audio.xochipaudio import XOChipAudio
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics
from controller.emulatorconfiguration import EmulatorConfiguration


class TestBeeperCoverage(unittest.TestCase):
    """Cover Beeper guard, test-tone, and volume-clamping paths."""

    def create_beeper(self) -> Beeper:
        """Create a beeper with its audio backend replaced by a mock."""
        diagnostics = Diagnostics()
        with patch("audio.beeper.AudioDevice") as audio_device:
            beeper = Beeper(diagnostics.reporter(DiagnosticSource.UNIT_TEST))
            beeper._audio_device = audio_device.return_value
        return beeper

    def test_start_while_already_playing_does_not_restart_device(self) -> None:
        """Repeated start calls leave the existing playback running."""
        beeper = self.create_beeper()

        beeper.start()
        beeper.start()

        self.assertTrue(beeper.is_playing)
        beeper._audio_device.start.assert_called_once()

    def test_test_without_configuration_does_nothing(self) -> None:
        """A test request without temporary configuration is ignored."""
        beeper = self.create_beeper()

        beeper.test()

        self.assertFalse(beeper.is_playing)
        beeper._audio_device.test.assert_not_called()

    def test_test_with_enabled_configuration_starts_test_tone_and_timer(self) -> None:
        """An enabled temporary configuration starts the test tone for 500 ms."""
        beeper = self.create_beeper()
        configuration = EmulatorConfiguration(sound_enabled=True)

        with patch("audio.beeper.QTimer") as timer_type:
            beeper._test_timer = timer_type.return_value
            beeper.test(configuration)

        self.assertTrue(beeper.is_playing)
        self.assertIs(beeper.configuration, configuration)
        beeper._audio_device.start.assert_called_once()
        beeper._audio_device.test.assert_called_once()
        beeper._test_timer.start.assert_called_once_with(500)

    def test_test_with_disabled_configuration_does_not_start_test_tone(self) -> None:
        """A disabled temporary configuration schedules stop but does not play."""
        beeper = self.create_beeper()
        configuration = EmulatorConfiguration(sound_enabled=False)

        with patch("audio.beeper.QTimer") as timer_type:
            beeper._test_timer = timer_type.return_value
            beeper.test(configuration)

        self.assertFalse(beeper.is_playing)
        beeper._audio_device.start.assert_not_called()
        beeper._audio_device.test.assert_not_called()
        beeper._test_timer.start.assert_called_once_with(500)

    def test_set_volume_clamps_values_below_zero(self) -> None:
        """Negative volume is clamped to zero before updating the backend."""
        beeper = self.create_beeper()

        beeper.set_volume(-25)

        self.assertEqual(beeper.volume, 0)
        beeper._audio_device.set_volume.assert_called_once_with(0)

    def test_set_volume_clamps_values_above_one_hundred(self) -> None:
        """Volume above one hundred is clamped to one hundred."""
        beeper = self.create_beeper()

        beeper.set_volume(125)

        self.assertEqual(beeper.volume, 100)
        beeper._audio_device.set_volume.assert_called_once_with(100)


class TestXOChipAudioValidationCoverage(unittest.TestCase):
    """Cover invalid pattern and pitch validation paths."""

    def test_load_pattern_rejects_non_sixteen_byte_pattern(self) -> None:
        """Reject an audio pattern whose length is not sixteen bytes."""
        audio = XOChipAudio()

        with self.assertRaisesRegex(ValueError, "exactly 16 bytes"):
            audio.load_pattern(bytes(15))

    def test_set_pitch_rejects_negative_value(self) -> None:
        """Reject a pitch below the unsigned eight-bit range."""
        audio = XOChipAudio()

        with self.assertRaisesRegex(ValueError, "0 through 255"):
            audio.set_pitch(-1)

    def test_set_pitch_rejects_value_above_byte_range(self) -> None:
        """Reject a pitch above the unsigned eight-bit range."""
        audio = XOChipAudio()

        with self.assertRaisesRegex(ValueError, "0 through 255"):
            audio.set_pitch(256)


if __name__ == "__main__":
    unittest.main()
