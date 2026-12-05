"""Edge-case tests for XO-CHIP framebuffer scrolling."""

from __future__ import annotations

import unittest
from unittest.mock import Mock

from emulator.constants import DISPLAY_HEIGHT, DISPLAY_WIDTH
from emulator.xochipframebuffer import XOChipFramebuffer


class TestXOChipFramebufferScrollEdges(unittest.TestCase):
    def setUp(self) -> None:
        self.framebuffer = XOChipFramebuffer(Mock(), Mock())

    def test_zero_vertical_scroll_is_a_noop(self) -> None:
        self.framebuffer.set_plane_pixel(0, 7, 8, True)
        self.framebuffer.set_plane_pixel(1, 9, 10, True)

        self.framebuffer.scroll_down(0)
        self.framebuffer.scroll_up(0)

        self.assertTrue(self.framebuffer.get_plane_pixel(0, 7, 8))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 9, 10))

    def test_vertical_scroll_by_display_height_clears_selected_plane_only(self) -> None:
        self.framebuffer.set_plane_pixel(0, 7, 8, True)
        self.framebuffer.set_plane_pixel(1, 9, 10, True)
        self.framebuffer.set_plane_mask(1)

        self.framebuffer.scroll_down(DISPLAY_HEIGHT)

        self.assertFalse(self.framebuffer.get_plane_pixel(0, 7, 8))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 9, 10))

    def test_zero_horizontal_scroll_is_a_noop(self) -> None:
        self.framebuffer.set_plane_pixel(0, 7, 8, True)
        self.framebuffer.set_plane_pixel(1, 9, 10, True)

        self.framebuffer.scroll_right(0)
        self.framebuffer.scroll_left(0)

        self.assertTrue(self.framebuffer.get_plane_pixel(0, 7, 8))
        self.assertTrue(self.framebuffer.get_plane_pixel(1, 9, 10))

    def test_horizontal_scroll_by_display_width_clears_selected_plane_only(self) -> None:
        self.framebuffer.set_plane_pixel(0, 7, 8, True)
        self.framebuffer.set_plane_pixel(1, 9, 10, True)
        self.framebuffer.set_plane_mask(2)

        self.framebuffer.scroll_right(DISPLAY_WIDTH)

        self.assertTrue(self.framebuffer.get_plane_pixel(0, 7, 8))
        self.assertFalse(self.framebuffer.get_plane_pixel(1, 9, 10))


if __name__ == "__main__":
    unittest.main()
