import unittest

import numpy as np

from audio.audiodevice import AudioDevice
from controller.diagnostic import DiagnosticSource
from controller.diagnostics import Diagnostics


class TestXOChipAudioDevice(unittest.TestCase):
    def setUp(self) -> None:
        diagnostics = Diagnostics()
        self.device = AudioDevice(diagnostics.reporter(DiagnosticSource.UNIT_TEST))

    def test_pattern_bits_are_rendered_most_significant_bit_first(self) -> None:
        self.device.set_xochip_audio(bytes([0x80]) + bytes(15), 64)
        self.device._enabled = True
        self.device._xochip_frequency = 44100.0
        output = np.zeros((8, 2), dtype=np.float32)

        self.device._callback(output, 8, None, None)

        self.assertGreater(output[0, 0], 0.0)
        self.assertTrue(np.all(output[1:] == 0.0))
        self.assertTrue(np.array_equal(output[:, 0], output[:, 1]))

    def test_pitch_controls_pattern_playback_rate(self) -> None:
        self.device.set_xochip_audio(bytes([0xFF]) * 16, 112)
        self.assertAlmostEqual(self.device._xochip_frequency, 8000.0)

    def test_pattern_position_continues_when_pattern_is_replaced(self) -> None:
        self.device.set_xochip_audio(bytes([0xFF]) * 16, 64)
        self.device._enabled = True
        output = np.zeros((16, 2), dtype=np.float32)
        self.device._callback(output, 16, None, None)
        position = self.device._xochip_position

        self.device.set_xochip_audio(bytes(16), 64)

        self.assertEqual(self.device._xochip_position, position)

    def test_stop_resets_pattern_position(self) -> None:
        self.device.set_xochip_audio(bytes([0xFF]) * 16, 64)
        self.device._xochip_position = 42.5

        self.device.stop()

        self.assertEqual(self.device._xochip_position, 0.0)

    def test_classic_square_wave_is_restored_with_none_pattern(self) -> None:
        self.device.set_xochip_audio(bytes([0xFF]) * 16, 64)
        self.device.set_xochip_audio(None)
        self.assertIsNone(self.device._xochip_pattern)


if __name__ == "__main__":
    unittest.main()
