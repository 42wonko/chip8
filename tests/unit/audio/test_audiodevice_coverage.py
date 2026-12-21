"""
Focused tests for AudioDevice error handling and less common callback paths.
"""

import unittest
from typing import cast
from unittest.mock import MagicMock, patch

import numpy as np

from audio.audiodevice import AudioDevice
from controller.diagnostics import DiagnosticReporter, Diagnostics
from controller.diagnostic import DiagnosticSource
from controller.emulatorconfiguration import EmulatorConfiguration


class FakeStream:
    """Minimal sounddevice stream replacement."""

    def __init__(self) -> None:
        self.started = False
        self.stopped = False
        self.closed = False

    def start(self) -> None:
        """Record that the stream was started."""
        self.started = True

    def stop(self) -> None:
        """Record that the stream was stopped."""
        self.stopped = True

    def close(self) -> None:
        """Record that the stream was closed."""
        self.closed = True


class FakePortAudioError(Exception):
    """Exception substitute for exercising PortAudio failure handling."""


class TestAudioDeviceCoverage(unittest.TestCase):
    """Exercise AudioDevice paths not covered by the basic backend tests."""

    def setUp(self) -> None:
        """Create an audio device with an observable diagnostic reporter."""
        self.reporter = MagicMock()
        self.device = AudioDevice(cast(DiagnosticReporter, self.reporter))

    def test_configuration_disables_output_without_restarting_same_device(self) -> None:
        """A disabled configuration updates settings and leaves the stream alone."""
        self.device._enabled = True
        configuration = EmulatorConfiguration(
            sound_enabled=False,
            sound_volume=35,
            beeper_frequency=880
        )

        with patch("audio.audiodevice.sd.OutputStream") as output_stream:
            self.device.apply_configuration(configuration)

        self.assertFalse(self.device._enabled)
        self.assertEqual(self.device._volume, 0.35)
        self.assertEqual(self.device._frequency, 880)
        output_stream.assert_not_called()

    def test_selected_device_failure_falls_back_to_default(self) -> None:
        """A selected output-device failure retries using the default device."""
        stream = FakeStream()
        self.device._audio_output_device = "USB Audio"

        with (
            patch("audio.audiodevice.sd.PortAudioError", FakePortAudioError),
            patch(
                "audio.audiodevice.sd.OutputStream",
                side_effect=[FakePortAudioError("selected device failed"), stream]
            ) as output_stream
        ):
            self.device.start()

        self.assertEqual(output_stream.call_count, 2)
        self.assertEqual(self.device._audio_output_device, "default")
        self.assertIs(self.device._stream, stream)
        self.assertTrue(stream.started)
        self.reporter.error.assert_called_once()

    def test_default_device_failure_leaves_stream_unset(self) -> None:
        """A failure opening the default device is reported without another retry."""
        with (
            patch("audio.audiodevice.sd.PortAudioError", FakePortAudioError),
            patch(
                "audio.audiodevice.sd.OutputStream",
                side_effect=FakePortAudioError("default device failed")
            ) as output_stream
        ):
            self.device.start()

        output_stream.assert_called_once()
        self.assertIsNone(self.device._stream)
        self.reporter.error.assert_called_once()

    def test_fallback_default_device_failure_is_reported(self) -> None:
        """Report both the selected-device and fallback-device failures."""
        self.device._audio_output_device = "USB Audio"

        with (
            patch("audio.audiodevice.sd.PortAudioError", FakePortAudioError),
            patch(
                "audio.audiodevice.sd.OutputStream",
                side_effect=[
                    FakePortAudioError("selected device failed"),
                    FakePortAudioError("default device failed")
                ]
            ) as output_stream
        ):
            self.device.start()

        self.assertEqual(output_stream.call_count, 2)
        self.assertEqual(self.device._audio_output_device, "default")
        self.assertIsNone(self.device._stream)
        self.assertEqual(self.reporter.error.call_count, 2)

    def test_shutdown_without_stream_is_safe(self) -> None:
        """Shutdown with no open stream does not report a close error."""
        self.device.shutdown()

        self.reporter.error.assert_not_called()

    def test_shutdown_reports_stream_close_failure_and_clears_reference(self) -> None:
        """A stream-stop failure is reported and the stream reference is cleared."""
        stream = MagicMock()
        stream.stop.side_effect = RuntimeError("stop failed")
        self.device._stream = stream

        self.device.shutdown()

        stream.stop.assert_called_once()
        stream.close.assert_not_called()
        self.reporter.error.assert_called_once()
        self.assertIsNone(self.device._stream)

    def test_test_enables_temporary_test_tone(self) -> None:
        """The test operation enables the test-tone override and starts output."""
        stream = FakeStream()

        with patch("audio.audiodevice.sd.OutputStream", return_value=stream):
            self.device.test()

        self.assertTrue(self.device._test_tone)
        self.assertTrue(self.device._enabled)
        self.assertTrue(stream.started)

    def test_xochip_audio_rejects_pattern_with_wrong_length(self) -> None:
        """Reject patterns that do not contain exactly sixteen bytes."""
        with self.assertRaises(ValueError):
            self.device.set_xochip_audio(bytes(15))

    def test_xochip_audio_rejects_pitch_outside_byte_range(self) -> None:
        """Reject pitch values outside the eight-bit range."""
        with self.assertRaises(ValueError):
            self.device.set_xochip_audio(bytes(16), 256)

    def test_device_enumeration_reports_backend_failure(self) -> None:
        """Return the default option and report a device-query failure."""
        with patch(
            "audio.audiodevice.sd.query_devices",
            side_effect=RuntimeError("query failed")
        ):
            devices = self.device.enumerate_audio_devices()

        self.assertEqual(devices, ["default"])
        self.reporter.error.assert_called_once()

    def test_callback_reports_nonempty_status(self) -> None:
        """A callback status is forwarded to the diagnostic reporter."""
        output = np.ones((8, 2), dtype=np.float32)

        self.device._callback(output, 8, None, "underflow")

        self.reporter.warning.assert_called_once()
        self.assertTrue(np.all(output == 0))

    def test_test_tone_overrides_xochip_pattern(self) -> None:
        """The test tone generates samples while an XO-CHIP pattern is selected."""
        self.device.set_xochip_audio(bytes(16))
        self.device._enabled = True
        self.device._test_tone = True
        output = np.zeros((32, 2), dtype=np.float32)

        self.device._callback(output, 32, None, None)

        self.assertTrue(np.any(output != 0))
        self.assertTrue(np.array_equal(output[:, 0], output[:, 1]))
        self.assertNotEqual(self.device._xochip_position, 0.0)


if __name__ == "__main__":
    unittest.main()
