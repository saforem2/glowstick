from __future__ import annotations

import unittest

from glowstick import color as color_mod
from glowstick.color import (
    Palette,
    _parse_ghostty_show_config,
    _iterm_appearance,
    load_palette,
)

GHOSTTY_SHOW_CONFIG_SAMPLE = """
font-family = Iosevka
palette = 0=#040404
palette = 1=#ff0000
palette = 2=#00ff00
palette = 3=#ffff00
palette = 4=#0000ff
palette = 5=#ff00ff
palette = 6=#00ffff
palette = 7=#ababab
palette = 8=#767676
palette = 9=#ff5f5f
palette = 10=#5fff5f
palette = 11=#ffff5f
palette = 12=#5f5fff
palette = 13=#ff5fff
palette = 14=#5fffff
palette = 15=#ffffff
background = #101010
foreground = #e0e0e0
window-colorspace = "srgb"
"""


class GhosttyParserTests(unittest.TestCase):
    def test_parses_full_config(self):
        pal = _parse_ghostty_show_config(GHOSTTY_SHOW_CONFIG_SAMPLE)
        self.assertIsNotNone(pal)
        assert pal is not None
        self.assertEqual(pal.source, "ghostty (show-config)")
        self.assertEqual(pal.colors[0], (4 / 255, 4 / 255, 4 / 255))
        self.assertEqual(pal.colors[7], (0xAB / 255,) * 3)
        self.assertEqual(pal.colors[15], (1.0, 1.0, 1.0))
        self.assertIsNotNone(pal.foreground)
        self.assertIsNotNone(pal.background)
        self.assertEqual(pal.background, (16 / 255, 16 / 255, 16 / 255))

    def test_missing_slot_rejects(self):
        text = GHOSTTY_SHOW_CONFIG_SAMPLE.replace("palette = 3=#ffff00\n", "")
        self.assertIsNone(_parse_ghostty_show_config(text))

    def test_ignores_unrelated_lines(self):
        text = GHOSTTY_SHOW_CONFIG_SAMPLE + "keybind = ctrl+a=foo\n"
        self.assertIsNotNone(_parse_ghostty_show_config(text))


class ITermParsingTests(unittest.TestCase):
    def test_iterm_profile_picks_light_over_base_when_requested(self):
        # Unit-test the helper logic without touching the real plist.
        import types

        profile = {
            "Ansi 0 Color": {"Red Component": 0.0, "Green Component": 0.0, "Blue Component": 0.0},
            "Ansi 0 Color (Dark)": {"Red Component": 0.1, "Green Component": 0.1, "Blue Component": 0.1},
            "Ansi 0 Color (Light)": {"Red Component": 0.9, "Green Component": 0.9, "Blue Component": 0.9},
        }
        pick_dark = color_mod._iterm_color(profile, "Ansi 0 Color", "dark")
        pick_light = color_mod._iterm_color(profile, "Ansi 0 Color", "light")
        self.assertEqual(pick_dark, (0.1, 0.1, 0.1))
        self.assertEqual(pick_light, (0.9, 0.9, 0.9))

    def test_iterm_appearance_env_default(self):
        result = _iterm_appearance()
        self.assertIn(result, {"light", "dark"})


class LoadPaletteFallbackTests(unittest.TestCase):
    def test_force_default_wins(self):
        self.assertEqual(load_palette(None, True).source, "xterm-default")


if __name__ == "__main__":
    unittest.main()
