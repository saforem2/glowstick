"""Palette rendering, exporting, linting and gradient for `glowstick palette`."""

from __future__ import annotations

import json

from .color import (
    ANSI_NAMES,
    Palette,
    contrast_grade,
    contrast_ratio,
    format_color,
    oklab_to_oklch,
    oklab_to_rgb,
    rgb_to_oklab,
    to_hex,
)

RESET = "\033[0m"


def _sgr_bg(i: int) -> str:
    """Background SGR for ANSI color slot *i* (0-7 normal, 8-15 bright)."""
    if i < 8:
        return f"\033[{40 + i}m"
    return f"\033[{100 + (i - 8)}m"


def _sgr_256(n: int) -> str:
    return f"\033[48;5;{n}m"


def render_swatches(pal: Palette, out) -> None:
    """Swatches drawn with terminal ANSI colors (SGR 40-47/100-107).

    The rendered color is whatever the terminal/theme maps those slots to,
    exactly like the artwork scripts; it does not depend on the parsed palette,
    which is why the hex column is printed alongside.
    """
    fg, bg = pal.resolve_fg(), pal.resolve_bg()
    for i in range(16):
        rgb = pal.colors[i]
        out.write(f"{i:>2}  {ANSI_NAMES[i]:<14} {_sgr_bg(i)}        {RESET}  {to_hex(rgb)}\n")
    out.write(f"fg {to_hex(fg)}   bg {to_hex(bg)}\n")


def render_grid(pal: Palette, out) -> None:
    """Two rows of 8 colored cells, drawn with terminal ANSI backgrounds."""
    cells = [f"{_sgr_bg(i)}      {RESET}" for i in range(16)]
    out.write("".join(cells[:8]) + "\n" + "".join(cells[8:]) + "\n")


def render_256(colors, out, *, terminal_indexed: bool = True) -> None:
    """Draw the 256-color table.

    With terminal_indexed=True (the default) each cell uses SGR 48;5;n, so the
    output shows the terminal's own 256-color cube like the artwork scripts do.
    Pass False to render the supplied colors as truecolor (used by --derived,
    which has no corresponding SGR indices).
    """
    for i, rgb in enumerate(colors):
        if terminal_indexed:
            cell = _sgr_256(i)
            note = ""
        else:
            r, g, b = (round(c * 255) for c in rgb)
            cell = f"\033[48;2;{r};{g};{b}m"
            note = f" {to_hex(rgb)}"
        out.write(f"{i:>3} {cell}     {RESET}{note}\n")
        if (i + 1) % 16 == 0:
            out.write("\n")


def export(pal: Palette, fmt: str, out) -> int:
    if fmt == "json":
        json.dump({name: to_hex(rgb) for name, rgb in _named(pal)}, out, indent=2)
        out.write("\n")
        return 0
    if fmt == "yaml":
        for name, rgb in _named(pal):
            out.write(f"{name}: '{to_hex(rgb)}'\n")
        return 0
    if fmt == "css":
        out.write(":root {\n")
        for name, rgb in _named(pal):
            out.write(f"  --color-{name}: {to_hex(rgb)};\n")
        out.write("  color-scheme: dark;\n}\n")
        return 0
    if fmt == "css-oklch":
        out.write(":root {\n")
        for name, rgb in _named(pal):
            L, a, b = rgb_to_oklab(*rgb)
            L, C, H = oklab_to_oklch(L, a, b)
            out.write(f"  --color-{name}: oklch({L:.4f} {C:.4f} {H:.1f});\n")
        out.write("  color-scheme: dark;\n}\n")
        return 0
    if fmt == "scss":
        for name, rgb in _named(pal):
            out.write(f"${name}: {to_hex(rgb)};\n")
        return 0
    # hex/rgb/hsl/oklch/oklab: name<TAB>value lines
    for name, rgb in _named(pal):
        out.write(f"{name}\t{format_color(rgb, fmt)}\n")
    return 0


def _named(pal: Palette):
    yield from zip(ANSI_NAMES, pal.colors)
    yield "foreground", pal.resolve_fg()
    yield "background", pal.resolve_bg()


def check(pal: Palette, out) -> int:
    """Lint palette; return exit code (0 ok, 1 problems found)."""
    problems = 0

    def warn(msg):
        nonlocal problems
        problems += 1
        out.write(f"warn: {msg}\n")

    for i in range(16):
        for j in range(i + 1, 16):
            if pal.colors[i] == pal.colors[j]:
                warn(f"color{i} and color{j} are identical ({to_hex(pal.colors[i])})")
    for i in range(8):
        if pal.colors[i] == pal.colors[i + 8]:
            warn(f"color{i} == bright color{i + 8} ({ANSI_NAMES[i]})")
    fg = pal.resolve_fg()
    bg = pal.resolve_bg()
    fg_bg = contrast_ratio(fg, bg)
    out.write(f"fg/bg contrast: {fg_bg:.2f} ({contrast_grade(fg_bg)})\n")
    if fg_bg < 4.5:
        problems += 1
        out.write("warn: fg/bg below WCAG AA (4.5)\n")
    for i, rgb in enumerate(pal.colors):
        r_ = contrast_ratio(rgb, bg)
        if r_ < 2.0:
            out.write(f"note: color{i} ({ANSI_NAMES[i]}) contrast on bg is {r_:.2f}\n")
    if problems == 0:
        out.write("ok: no problems found\n")
        return 0
    out.write(f"{problems} problem(s)\n")
    return 1


def gradient(a: str, b: str, steps: int, out, space: str = "oklab") -> int:
    if steps < 2:
        raise ValueError("--steps must be >= 2")
    ca, cb = _to_rgb(a), _to_rgb(b)
    if ca is None or cb is None:
        bad = a if ca is None else b
        raise ValueError(f"cannot parse color: {bad!r}")
    if space == "oklab":
        ca, cb = rgb_to_oklab(*ca), rgb_to_oklab(*cb)
        interp = lambda t: oklab_to_rgb(*(x + (y - x) * t for x, y in zip(ca, cb)))
    elif space == "rgb":
        interp = lambda t: tuple(x + (y - x) * t for x, y in zip(ca, cb))
    else:
        raise ValueError(f"unknown interpolation space: {space}")
    for i in range(steps):
        t = i / (steps - 1)
        r, g, b = (round(c * 255) for c in interp(t))
        out.write(f"\033[48;2;{r};{g};{b}m   {RESET}")
    out.write("\n")
    return 0


def _to_rgb(s: str):
    s = s.strip()
    try:
        return _parse_any(s)
    except ValueError:
        return None


def _parse_any(s: str):
    from .color import parse_hex
    if s.startswith("oklch("):
        parts = _inside(s).replace(",", " ").split()
        L, C, H = (float(p.rstrip("%")) for p in parts)
        if parts[0].endswith("%"):
            L /= 100
        return oklab_to_rgb(*oklch_to_oklab(L, C, H))
    if s.startswith("oklab("):
        parts = _inside(s).replace(",", " ").split()
        return oklab_to_rgb(*(float(p) for p in parts))
    if s.startswith("rgb"):
        vals = [float(p) for p in _inside(s).replace(",", " ").split()]
        if all(v <= 1 for v in vals):
            return tuple(vals)
        return tuple(v / 255 for v in vals)
    return parse_hex(s if s.startswith("#") else "#" + s)


def _inside(s: str) -> str:
    return s[s.index("(") + 1 : s.rindex(")")]


# --- exporters -----------------------------------------------------------------

def export_kitty(pal: Palette) -> str:
    lines = ["# kitty.conf colors (generated by glowstick)"]
    for i, rgb in enumerate(pal.colors):
        lines.append(f"color{i} {to_hex(rgb)}")
    lines.append(f"foreground {to_hex(pal.resolve_fg())}")
    lines.append(f"background {to_hex(pal.resolve_bg())}")
    return "\n".join(lines) + "\n"


def export_alacritty(pal: Palette) -> str:
    n = ANSI_NAMES
    lines = [
        "# alacritty.toml colors section (generated by glowstick)",
        "[colors.primary]",
        f'foreground = "{to_hex(pal.resolve_fg())}"',
        f'background = "{to_hex(pal.resolve_bg())}"',
        "",
        "[colors.normal]",
    ]
    for i in range(8):
        lines.append(f'{n[i]} = "{to_hex(pal.colors[i])}"')
    lines.append("")
    lines.append("[colors.bright]")
    for i in range(8, 16):
        lines.append(f'{n[i]} = "{to_hex(pal.colors[i])}"')
    return "\n".join(lines) + "\n"


def export_wezterm(pal: Palette) -> str:
    n = ANSI_NAMES
    lines = [
        "-- wezterm.lua colors (generated by glowstick)",
        "local wezterm = require 'wezterm'",
        "return {",
        f"  foreground = '{to_hex(pal.resolve_fg())}',",
        f"  background = '{to_hex(pal.resolve_bg())}',",
        "  ansi = {",
    ]
    lines += [f"    '{to_hex(pal.colors[i])}'," for i in range(8)]
    lines += ["  },", "  brights = {"]
    lines += [f"    '{to_hex(pal.colors[i])}'," for i in range(8, 16)]
    lines += ["  },", "}"]
    return "\n".join(lines) + "\n"


def export_ghostty(pal: Palette) -> str:
    lines = ["# ghostty config colors (generated by glowstick)"]
    for i, rgb in enumerate(pal.colors):
        lines.append(f"palette = {i}={to_hex(rgb)}")
    lines.append(f"foreground = {to_hex(pal.resolve_fg())}")
    lines.append(f"background = {to_hex(pal.resolve_bg())}")
    return "\n".join(lines) + "\n"


EXPORTERS = {
    "kitty": export_kitty,
    "alacritty": export_alacritty,
    "wezterm": export_wezterm,
    "ghostty": export_ghostty,
}
