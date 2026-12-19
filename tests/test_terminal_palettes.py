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


class ITermConversionTests(unittest.TestCase):
    def test_p3_to_srgb_matches_coregraphics(self):
        # Reference values from CGColor(displayP3 -> sRGB) on macOS.
        from glowstick.color import _p3_to_srgb

        cases = {
            (0.0, 0.6784, 0.2196): (0.0, 0.691102, 0.103543),
            (1.0, 0.3216, 0.3216): (1.0, 0.237072, 0.285844),
            (0.3306, 0.7262, 0.8186): (0.000106, 0.737276, 0.831343),
        }
        for src, expected in cases.items():
            got = _p3_to_srgb(src)
            for g, e in zip(got, expected):
                self.assertAlmostEqual(g, e, places=3)

    def test_p3_to_srgb_keeps_neutral_gray(self):
        from glowstick.color import _p3_to_srgb

        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            got = _p3_to_srgb((t, t, t))
            for g in got:
                self.assertAlmostEqual(g, t, delta=2e-4)

    def test_p3_entry_is_converted_in_component(self):
        from glowstick.color import _iterm_component

        entry = {"Red Component": 1.0, "Green Component": 0.3216, "Blue Component": 0.3216,
                 "Color Space": "P3"}
        got = _iterm_component(entry)
        self.assertAlmostEqual(got[0], 1.0, places=3)
        self.assertAlmostEqual(got[1], 0.237072, places=3)
        self.assertAlmostEqual(got[2], 0.285844, places=3)

    def test_srgb_entry_is_not_converted(self):
        from glowstick.color import _iterm_component

        entry = {"Red Component": 0.25, "Green Component": 0.5, "Blue Component": 0.75,
                 "Color Space": "sRGB"}
        self.assertEqual(_iterm_component(entry), (0.25, 0.5, 0.75))


class GhosttyColorspaceTests(unittest.TestCase):
    def test_display_p3_config_is_converted(self):
        from glowstick.color import _parse_ghostty_show_config

        base = GHOSTTY_SHOW_CONFIG_SAMPLE
        p3 = base + "window-colorspace = display-p3\n"
        s_ = _parse_ghostty_show_config(base)
        p = _parse_ghostty_show_config(p3)
        self.assertIsNotNone(p)
        self.assertIn("display-p3", p.source)
        # red slot #ff0000 in P3 should NOT round-trip to pure (1,0,0) in sRGB
        self.assertNotEqual(p.colors[1], s_.colors[1])
        # grayscale stays gray
        self.assertAlmostEqual(p.colors[7][0], p.colors[7][1], places=3)

    def test_srgb_config_unchanged(self):
        from glowstick.color import _parse_ghostty_show_config

        text = GHOSTTY_SHOW_CONFIG_SAMPLE + "window-colorspace = srgb\n"
        p = _parse_ghostty_show_config(text)
        self.assertNotIn("display-p3", p.source)
