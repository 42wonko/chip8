"""
@file test_xochip_target_selection.py

@brief Tests for XO-CHIP assembler target selection.
"""

import unittest

from assembler.target import Target
from assembler.target_selector import TargetSelector


class XOChipTargetSelectionTest(unittest.TestCase):
    """Tests for XO-CHIP target names and aliases."""

    def setUp(self) -> None:
        self.selector = TargetSelector()

    def test_xochip_target_is_discovered(self) -> None:
        result = self.selector.select("TARGET XOCHIP", None)
        self.assertIs(result.target, Target.XOCHIP)
        self.assertTrue(result.from_source)

    def test_xo_chip_target_alias_is_discovered(self) -> None:
        result = self.selector.select("TARGET XO-CHIP", None)
        self.assertIs(result.target, Target.XOCHIP)
        self.assertTrue(result.from_source)

    def test_xochip_long_alias_is_discovered(self) -> None:
        result = self.selector.select("TARGET XOCHIP", Target.COSMAC)
        self.assertIs(result.target, Target.XOCHIP)
        self.assertTrue(result.from_source)


if __name__ == "__main__":
    unittest.main()
