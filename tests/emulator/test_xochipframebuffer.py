"""Unit tests for the XO-CHIP two-plane framebuffer."""

from __future__ import annotations

import unittest
from unittest.mock import Mock

from emulator.chip8framebuffer import SUPERCHIP_DISPLAY_HEIGHT, SUPERCHIP_DISPLAY_WIDTH
from emulator.constants import DISPLAY_HEIGHT, DISPLAY_WIDTH
from emulator.xochipframebuffer import XOChipFramebuffer


class TestXOChipFramebuffer(unittest.TestCase):
    def setUp(self) -> None:
        self.framebuffer = XOChipFramebuffer(Mock(), Mock())

    def test_initial_state_selects_plane_one(self) -> None:
        self.assertEqual(self.framebuffer.plane_mask, 1)
        self.assertEqual(self.framebuffer.width, DISPLAY_WIDTH)
        self.assertEqual(self.framebuffer.height, DISPLAY_HEIGHT)
        self.assertEqual(self.framebuffer.display_pixels().max(), 0)

    def test_plane_mask_selects_independent_planes(self) -> None:
        self.framebuffer.set_plane_pixel(0, 2, 3, True)
        self.framebuffer.set_plane_pixel(1, 4, 5, True)

        self.framebuffer.set_plane_mask(1)
        self.framebuffer.set_pixel(6, 7, True)
        self.assertTrue(self.framebuffer.get_plane_pixel(0, 6, 7))
        self.assertFalse(self.framebuffer.get_plane_pixel(1, 6, 7))

        self.framebuffer.set_plane_mask(2)
        self.framebuffer.set_pixel(8, 9, True)
        self.assertFalse(self.framebuffer.get_plane_pixel(0, 8, 9))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 8, 9))

    def test_composite_pixels_represent_all_four_values(self) -> None:
        self.framebuffer.set_plane_pixel(0, 1, 1, True)
        self.framebuffer.set_plane_pixel(1, 2, 2, True)
        self.framebuffer.set_plane_pixel(0, 3, 3, True)
        self.framebuffer.set_plane_pixel(1, 3, 3, True)

        pixels = self.framebuffer.display_pixels()
        self.assertEqual(int(pixels[1, 1]), 1)
        self.assertEqual(int(pixels[2, 2]), 2)
        self.assertEqual(int(pixels[3, 3]), 3)
        self.assertEqual(int(pixels[4, 4]), 0)

    def test_boolean_pixels_reports_either_plane(self) -> None:
        self.framebuffer.set_plane_pixel(1, 7, 8, True)
        self.assertTrue(self.framebuffer.pixels()[8, 7])
        self.assertTrue(self.framebuffer.get_pixel(7, 8))

    def test_clear_only_clears_selected_planes(self) -> None:
        self.framebuffer.set_plane_pixel(0, 1, 1, True)
        self.framebuffer.set_plane_pixel(1, 1, 1, True)

        self.framebuffer.set_plane_mask(1)
        self.framebuffer.clear()

        self.assertFalse(self.framebuffer.get_plane_pixel(0, 1, 1))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 1, 1))

    def test_clear_with_no_planes_selected_does_nothing(self) -> None:
        self.framebuffer.set_plane_pixel(0, 1, 1, True)
        self.framebuffer.set_plane_pixel(1, 1, 1, True)
        self.framebuffer.set_plane_mask(0)

        self.framebuffer.clear()

        self.assertTrue(self.framebuffer.get_plane_pixel(0, 1, 1))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 1, 1))

    def test_xor_collision_is_reported_for_selected_planes(self) -> None:
        self.framebuffer.set_plane_pixel(1, 4, 4, True)
        self.framebuffer.set_plane_mask(1)
        self.assertFalse(self.framebuffer.xor_pixel(4, 4))

        self.framebuffer.set_plane_mask(2)
        self.assertTrue(self.framebuffer.xor_pixel(4, 4))

    def test_scroll_up_affects_only_selected_plane(self) -> None:
        self.framebuffer.set_plane_pixel(0, 10, 10, True)
        self.framebuffer.set_plane_pixel(1, 10, 10, True)
        self.framebuffer.set_plane_mask(1)

        self.framebuffer.scroll_up(2)

        self.assertTrue(self.framebuffer.get_plane_pixel(0, 10, 8))
        self.assertFalse(self.framebuffer.get_plane_pixel(0, 10, 10))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 10, 10))

    def test_scroll_down_right_and_left_do_not_wrap(self) -> None:
        self.framebuffer.set_plane_pixel(0, 5, 5, True)
        self.framebuffer.scroll_down(1)
        self.assertTrue(self.framebuffer.get_plane_pixel(0, 5, 6))
        self.assertFalse(self.framebuffer.get_plane_pixel(0, 5, 5))

        self.framebuffer.scroll_right(2)
        self.assertTrue(self.framebuffer.get_plane_pixel(0, 7, 6))
        self.assertFalse(self.framebuffer.get_plane_pixel(0, 5, 6))

        self.framebuffer.scroll_left(2)
        self.assertTrue(self.framebuffer.get_plane_pixel(0, 5, 6))
        self.assertFalse(self.framebuffer.get_plane_pixel(0, 7, 6))

    def test_plane_mask_zero_prevents_scrolling(self) -> None:
        self.framebuffer.set_plane_pixel(0, 5, 5, True)
        self.framebuffer.set_plane_mask(0)

        self.framebuffer.scroll_up(1)

        self.assertTrue(self.framebuffer.get_plane_pixel(0, 5, 5))

    def test_resolution_change_clears_both_planes(self) -> None:
        self.framebuffer.set_plane_pixel(0, 1, 1, True)
        self.framebuffer.set_plane_pixel(1, 1, 1, True)

        self.framebuffer.set_resolution(SUPERCHIP_DISPLAY_WIDTH, SUPERCHIP_DISPLAY_HEIGHT)

        self.assertEqual(self.framebuffer.width, SUPERCHIP_DISPLAY_WIDTH)
        self.assertEqual(self.framebuffer.height, SUPERCHIP_DISPLAY_HEIGHT)
        self.assertFalse(self.framebuffer.get_plane_pixel(0, 1, 1))
        self.assertFalse(self.framebuffer.get_plane_pixel(1, 1, 1))

    def test_reset_restores_default_plane_and_resolution(self) -> None:
        self.framebuffer.set_plane_mask(3)
        self.framebuffer.set_resolution(SUPERCHIP_DISPLAY_WIDTH, SUPERCHIP_DISPLAY_HEIGHT)
        self.framebuffer.set_plane_pixel(1, 2, 2, True)

        self.framebuffer.reset()

        self.assertEqual(self.framebuffer.plane_mask, 1)
        self.assertEqual(self.framebuffer.width, DISPLAY_WIDTH)
        self.assertEqual(self.framebuffer.height, DISPLAY_HEIGHT)
        self.assertFalse(self.framebuffer.get_pixel(2, 2))

    def test_invalid_plane_masks_are_rejected(self) -> None:
        for mask in (-1, 4):
            with self.subTest(mask=mask):
                with self.assertRaises(ValueError):
                    self.framebuffer.set_plane_mask(mask)

    def test_invalid_plane_index_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.framebuffer.get_plane_pixel(2, 0, 0)

    def test_scroll_distance_larger_than_display_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.framebuffer.scroll_up(DISPLAY_HEIGHT + 1)
        with self.assertRaises(ValueError):
            self.framebuffer.scroll_left(DISPLAY_WIDTH + 1)

    def test_display_arrays_are_read_only(self) -> None:
        with self.assertRaises(ValueError):
            self.framebuffer.display_pixels()[0, 0] = 1
        with self.assertRaises(ValueError):
            self.framebuffer.pixels()[0, 0] = True




class _TestRegisters:
    def __init__(self) -> None:
        self.values = [0] * 16
        self.i = 0

    def __getitem__(self, index: int) -> int:
        return self.values[index]

    def write_register(self, index: int, value: int) -> None:
        self.values[index] = value & 0xFF


class _TestMemory:
    def __init__(self) -> None:
        self.data = bytearray(0x10000)

    def read_byte(self, address: int) -> int:
        return self.data[address]


class _TestMachine:
    def __init__(self) -> None:
        self.framebuffer = XOChipFramebuffer(Mock(), Mock())
        self.registers = _TestRegisters()
        self.memory = _TestMemory()


class TestXOChipDisplayInstructions(unittest.TestCase):
    def setUp(self) -> None:
        from chip8.isa.xochipisa import XOChipInstructionSetArchitecture

        self.isa = XOChipInstructionSetArchitecture()
        self.machine = _TestMachine()

    def test_fn01_selects_plane_mask(self) -> None:
        instruction = self.isa.decode(0x200, 0xF201)
        self.isa.execute(self.machine, instruction)
        self.assertEqual(self.machine.framebuffer.plane_mask, 2)

    def test_00dn_scrolls_only_selected_plane_up(self) -> None:
        self.machine.framebuffer.set_plane_pixel(0, 5, 5, True)
        self.machine.framebuffer.set_plane_pixel(1, 5, 5, True)
        self.machine.framebuffer.set_plane_mask(2)

        instruction = self.isa.decode(0x200, 0x00D2)
        result = self.isa.execute(self.machine, instruction)

        self.assertTrue(result.display_changed)
        self.assertTrue(self.machine.framebuffer.get_plane_pixel(0, 5, 5))
        self.assertTrue(self.machine.framebuffer.get_plane_pixel(1, 5, 3))

    def test_draw_with_both_planes_uses_sequential_sprite_data(self) -> None:
        self.machine.framebuffer.set_plane_mask(3)
        self.machine.registers.i = 0x100
        self.machine.memory.data[0x100] = 0x80
        self.machine.memory.data[0x101] = 0x40

        instruction = self.isa.decode(0x200, 0xD011)
        result = self.isa.execute(self.machine, instruction)

        pixels = self.machine.framebuffer.display_pixels()
        self.assertEqual(int(pixels[0, 0]), 1)
        self.assertEqual(int(pixels[0, 1]), 2)
        self.assertTrue(result.display_changed)

    def test_draw_to_plane_two_alone_uses_sprite_at_i(self) -> None:
        self.machine.framebuffer.set_plane_mask(2)
        self.machine.registers.i = 0x100
        self.machine.memory.data[0x100] = 0x20

        instruction = self.isa.decode(0x200, 0xD011)
        self.isa.execute(self.machine, instruction)

        pixels = self.machine.framebuffer.display_pixels()
        self.assertEqual(int(pixels[0, 2]), 2)
        self.assertEqual(int(pixels[0, 1]), 0)

    def test_draw_collision_is_reported_if_either_plane_collides(self) -> None:
        self.machine.framebuffer.set_plane_mask(3)
        self.machine.framebuffer.set_plane_pixel(0, 0, 0, True)
        self.machine.registers.i = 0x100
        self.machine.memory.data[0x100] = 0x80
        self.machine.memory.data[0x101] = 0x80

        instruction = self.isa.decode(0x200, 0xD011)
        self.isa.execute(self.machine, instruction)

        self.assertEqual(self.machine.registers[0xF], 1)
        self.assertFalse(self.machine.framebuffer.get_plane_pixel(0, 0, 0))
        self.assertTrue(self.machine.framebuffer.get_plane_pixel(1, 0, 0))


    def test_dxy0_draws_16_by_16_in_high_resolution_for_both_planes(self) -> None:
        from emulator.chip8framebuffer import (
            SUPERCHIP_DISPLAY_HEIGHT,
            SUPERCHIP_DISPLAY_WIDTH,
        )

        self.machine.framebuffer.set_resolution(SUPERCHIP_DISPLAY_WIDTH, SUPERCHIP_DISPLAY_HEIGHT)
        self.machine.framebuffer.set_plane_mask(3)
        self.machine.registers.i = 0x200
        self.machine.memory.data[0x200] = 0x80
        self.machine.memory.data[0x201] = 0x01
        self.machine.memory.data[0x220] = 0x40
        self.machine.memory.data[0x221] = 0x02

        instruction = self.isa.decode(0x300, 0xD010)
        self.isa.execute(self.machine, instruction)

        pixels = self.machine.framebuffer.display_pixels()
        self.assertEqual(int(pixels[0, 0]), 1)
        self.assertEqual(int(pixels[0, 15]), 1)
        self.assertEqual(int(pixels[0, 1]), 2)
        self.assertEqual(int(pixels[0, 14]), 2)

    def test_dxy0_remains_8_by_16_in_low_resolution(self) -> None:
        self.machine.framebuffer.set_plane_mask(1)
        self.machine.registers.i = 0x200
        self.machine.memory.data[0x200] = 0x80

        instruction = self.isa.decode(0x300, 0xD010)
        self.isa.execute(self.machine, instruction)

        pixels = self.machine.framebuffer.display_pixels()
        self.assertEqual(int(pixels[0, 0]), 1)
        self.assertEqual(int(pixels[0, 8]), 0)


if __name__ == "__main__":
    unittest.main()
