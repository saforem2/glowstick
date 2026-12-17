from __future__ import annotations

import io
import unittest

from glowstick.color import Palette, derived_256, format_color, xterm_256
from glowstick.palette import (
    _named,
    export,
    render_256,
    render_grid,
    render_swatches,
)

TRUECOLOR = "\033[48;2;"


class SwatchRenderingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pal = Palette.default()

    def test_swatches_use_terminal_ansi_slots(self) -> None:
        out = io.StringIO()
        render_swatches(self.pal, out)
        text = out.getvalue()

        self.assertNotIn(TRUECOLOR, text)
        for i in range(8):
            self.assertIn(f"\033[{40 + i}m", text)
            self.assertIn(f"\033[{100 + i}m", text)
        self.assertTrue(text.endswith("fg #e5e5e5   bg #000000\n"))

    def test_grid_uses_terminal_ansi_slots(self) -> None:
        out = io.StringIO()
        render_grid(self.pal, out)
        text = out.getvalue()

        self.assertNotIn(TRUECOLOR, text)
        self.assertEqual(text.count("\033[0m"), 16)
        for i in range(8):
            self.assertIn(f"\033[{40 + i}m", text)
            self.assertIn(f"\033[{100 + i}m", text)

    def test_xterm_256_uses_indexed_sgr(self) -> None:
        out = io.StringIO()
        render_256(xterm_256(), out)
        text = out.getvalue()

        self.assertNotIn(TRUECOLOR, text)
        self.assertIn("\033[48;5;0m", text)
        self.assertIn("\033[48;5;255m", text)

    def test_derived_256_stays_truecolor(self) -> None:
        out = io.StringIO()
        render_256(derived_256(self.pal), out, terminal_indexed=False)
        text = out.getvalue()

        self.assertIn(TRUECOLOR, text)
        self.assertNotIn("\033[48;5;", text)
        self.assertIn("#000000", text)


class CssExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pal = Palette.default()

    def _entries(self, fmt: str) -> dict[str, str]:
        out = io.StringIO()
        self.assertEqual(export(self.pal, fmt, out), 0)
        entries: dict[str, str] = {}
        for line in out.getvalue().splitlines():
            if line.startswith("  --color-"):
                name, value = line.strip()[len("--color-"):].rstrip(";").split(": ")
                entries[name] = value
        return entries

    def test_css_still_exports_hex(self) -> None:
        entries = self._entries("css")
        self.assertEqual(entries["black"], "#000000")
        self.assertEqual(entries["bright-red"], "#ff0000")

    def test_css_oklch_matches_oklch_formatter(self) -> None:
        entries = self._entries("css-oklch")
        expected = {name: format_color(rgb, "oklch") for name, rgb in _named(self.pal)}

        self.assertEqual(entries, expected)
        self.assertEqual(len(entries), 18)
        self.assertIn("foreground", entries)
        self.assertIn("background", entries)


if __name__ == "__main__":
    unittest.main()
