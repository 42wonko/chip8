"""
@file xochipframebuffer.py

@brief XO-CHIP two-plane framebuffer.

The two monochrome planes are composited into four pixel values for display.
The inherited boolean pixel interface remains available for callers that
only need to know whether a pixel is lit in either plane.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

from controller.applicationlogreporter import ApplicationLogReporter
from controller.diagnostics import DiagnosticReporter
from emulator.chip8framebuffer import Chip8Framebuffer
from emulator.constants import DISPLAY_HEIGHT, DISPLAY_WIDTH


class XOChipFramebuffer(Chip8Framebuffer):
    """Two independently selectable XO-CHIP display planes."""

    def __init__(self, diagnostics: DiagnosticReporter, logger: ApplicationLogReporter) -> None:
        """Create an empty two-plane framebuffer.

        @param diagnostics
            Diagnostic reporter shared with the base framebuffer.

        @param logger
            Application logger shared with the base framebuffer.
        """
        super().__init__(diagnostics, logger)
        self._planes: npt.NDArray[np.bool_] = np.zeros(
            (2, 64, 128),
            dtype=np.bool_
        )
        self._plane_mask = 0x1

    def reset(self) -> None:
        """Clear both planes and restore the default display state."""
        self._planes.fill(False)
        self._display_width = DISPLAY_WIDTH
        self._display_height = DISPLAY_HEIGHT
        self._plane_mask = 0x1

    def clear(self) -> None:
        """Clear only the currently selected display planes."""
        for plane in range(2):
            if self._plane_mask & (1 << plane):
                self._planes[plane].fill(False)

    @property
    def plane_mask(self) -> int:
        """Return the active two-bit drawing-plane mask."""
        return self._plane_mask

    def set_plane_mask(self, mask: int) -> None:
        """Select drawing planes using a two-bit bitmask.

        @param mask
            Plane selection: bit 0 selects plane 1 and bit 1 selects plane 2.
        """
        if not 0 <= mask <= 0x3:
            raise ValueError("XO-CHIP plane mask must be between 0 and 3.")
        self._plane_mask = mask

    def set_resolution(self, width: int, height: int) -> None:
        """Change resolution and clear both planes as required by XO-CHIP.

        @param width
            Requested display width.

        @param height
            Requested display height.
        """
        super().set_resolution(width, height)
        self._planes.fill(False)

    def pixels(self) -> npt.NDArray[np.bool_]:
        """Return a read-only boolean projection of pixels lit on either plane.

        @return
            Read-only monochrome projection of the two display planes.
        """
        pixels = np.logical_or(
            self._planes[0, :self._display_height, :self._display_width],
            self._planes[1, :self._display_height, :self._display_width]
        )
        pixels.flags.writeable = False
        return pixels

    def display_pixels(self) -> npt.NDArray[np.uint8]:
        """Return the four-state composite display image.

        Bit 0 represents plane 1 and bit 1 represents plane 2.

        @return
            Read-only array containing values 0 through 3.
        """
        pixels = (
            self._planes[0, :self._display_height, :self._display_width].astype(np.uint8)
            | (self._planes[1, :self._display_height, :self._display_width].astype(np.uint8) << 1)
        ).astype(np.uint8)
        pixels.flags.writeable = False
        return pixels

    def get_pixel(self, x: int, y: int) -> bool:
        """Return whether either plane contains the requested pixel.

        @param x
            Horizontal pixel coordinate.

        @param y
            Vertical pixel coordinate.

        @return
            True if either plane is set at the coordinate.
        """
        x %= self._display_width
        y %= self._display_height
        return bool(self._planes[0, y, x] or self._planes[1, y, x])

    def get_plane_pixel(self, plane: int, x: int, y: int) -> bool:
        """Return a pixel from one display plane.

        @param plane
            Plane index, zero or one.

        @param x
            Horizontal pixel coordinate.

        @param y
            Vertical pixel coordinate.

        @return
            Pixel state.
        """
        self._validate_plane(plane)
        return bool(self._planes[plane, y % self._display_height, x % self._display_width])

    def set_pixel(self, x: int, y: int, value: bool) -> None:
        """Set the requested pixel in every currently selected plane.

        @param x
            Horizontal pixel coordinate.

        @param y
            Vertical pixel coordinate.

        @param value
            New pixel state.
        """
        x %= self._display_width
        y %= self._display_height
        for plane in range(2):
            if self._plane_mask & (1 << plane):
                self._planes[plane, y, x] = value

    def set_plane_pixel(self, plane: int, x: int, y: int, value: bool) -> None:
        """Set a pixel in a specific plane.

        @param plane
            Plane index, zero or one.

        @param x
            Horizontal pixel coordinate.

        @param y
            Vertical pixel coordinate.

        @param value
            New pixel state.
        """
        self._validate_plane(plane)
        self._planes[plane, y % self._display_height, x % self._display_width] = value

    def xor_pixel(self, x: int, y: int) -> bool:
        """Toggle selected planes and report whether any collision occurred.

        @param x
            Horizontal pixel coordinate.

        @param y
            Vertical pixel coordinate.

        @return
            True if any selected plane changed from set to cleared.
        """
        collision = False
        for plane in range(2):
            if self._plane_mask & (1 << plane):
                collision |= self.xor_plane_pixel(plane, x, y)
        return collision

    def xor_plane_pixel(self, plane: int, x: int, y: int) -> bool:
        """Toggle one plane and report a set-to-clear collision.

        @param plane
            Plane index, zero or one.

        @param x
            Horizontal pixel coordinate.

        @param y
            Vertical pixel coordinate.

        @return
            True if the pixel changed from set to cleared.
        """
        self._validate_plane(plane)
        x %= self._display_width
        y %= self._display_height
        collision = bool(self._planes[plane, y, x])
        self._planes[plane, y, x] = not collision
        return collision

    def scroll_down(self, rows: int) -> None:
        """Scroll selected planes down without wrapping.

        @param rows
            Number of rows to scroll.
        """
        self._scroll_vertical(rows)

    def scroll_up(self, rows: int) -> None:
        """Scroll selected planes up without wrapping.

        @param rows
            Number of rows to scroll.
        """
        self._scroll_vertical(-rows)

    def scroll_right(self, columns: int = 4) -> None:
        """Scroll selected planes right without wrapping.

        @param columns
            Number of columns to scroll.
        """
        self._scroll_horizontal_selected(columns)

    def scroll_left(self, columns: int = 4) -> None:
        """Scroll selected planes left without wrapping.

        @param columns
            Number of columns to scroll.
        """
        self._scroll_horizontal_selected(-columns)

    def _scroll_vertical(self, distance: int) -> None:
        """Scroll selected planes vertically without wrapping.

        @param distance
            Positive values scroll down; negative values scroll up.
        """
        if abs(distance) > self._display_height:
            raise ValueError("Scroll distance exceeds the active display height.")
        if distance == 0:
            return
        for plane in range(2):
            if not self._plane_mask & (1 << plane):
                continue
            active = self._planes[plane, :self._display_height, :self._display_width]
            if abs(distance) >= self._display_height:
                active.fill(False)
            elif distance > 0:
                active[distance:, :] = active[:-distance, :].copy()
                active[:distance, :].fill(False)
            else:
                rows = -distance
                active[:-rows, :] = active[rows:, :].copy()
                active[-rows:, :].fill(False)

    def _scroll_horizontal_selected(self, distance: int) -> None:
        """Scroll selected planes horizontally without wrapping.

        @param distance
            Positive values scroll right; negative values scroll left.
        """
        if abs(distance) > self._display_width:
            raise ValueError("Scroll distance exceeds the active display width.")
        if distance == 0:
            return
        for plane in range(2):
            if not self._plane_mask & (1 << plane):
                continue
            active = self._planes[plane, :self._display_height, :self._display_width]
            if abs(distance) >= self._display_width:
                active.fill(False)
            elif distance > 0:
                active[:, distance:] = active[:, :-distance].copy()
                active[:, :distance].fill(False)
            else:
                columns = -distance
                active[:, :-columns] = active[:, columns:].copy()
                active[:, -columns:].fill(False)

    @staticmethod
    def _validate_plane(plane: int) -> None:
        """Validate a plane index.

        @param plane
            Plane index, zero or one.
        """
        if plane not in (0, 1):
            raise ValueError("XO-CHIP plane index must be zero or one.")
