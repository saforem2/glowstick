"""Color math and palette loading for glowstick.

Zero-dependency: OKLab/OKLCH per CSS Color 4, sRGB hex/RGB/HSL, WCAG 2.1
contrast. Palette files accept Xresources-style `*colorN: #rrggbb` lines.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass

# --- sRGB <-> linear ----------------------------------------------------------

def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(c: float) -> float:
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


# --- OKLab / OKLCH (CSS Color 4) ---------------------------------------------

def rgb_to_oklab(r: float, g: float, b: float) -> tuple[float, float, float]:
    lr, lg, lb = (_srgb_to_linear(c) for c in (r, g, b))
    l = 0.4122214708 * lr + 0.5363325363 * lg + 0.0514459929 * lb
    m = 0.2119034982 * lr + 0.6806995451 * lg + 0.1073969566 * lb
    s = 0.0883024619 * lr + 0.2817188376 * lg + 0.6299787005 * lb
    l_, m_, s_ = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def oklab_to_rgb(L: float, a: float, b: float) -> tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_**3, m_**3, s_**3
    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_ = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(round(_linear_to_srgb(max(0.0, min(1.0, c))), 4) for c in (r, g, b_))  # type: ignore[return-value]


def oklab_to_oklch(L: float, a: float, b: float) -> tuple[float, float, float]:
    C = math.hypot(a, b)
    H = math.degrees(math.atan2(b, a)) % 360.0
    return L, C, H


def oklch_to_oklab(L: float, C: float, H: float) -> tuple[float, float, float]:
    h = math.radians(H)
    return L, C * math.cos(h), C * math.sin(h)


# --- HSL ----------------------------------------------------------------------

def rgb_to_hsl(r: float, g: float, b: float) -> tuple[float, float, float]:
    mx, mn = max(r, g, b), min(r, g, b)
    l = (mx + mn) / 2
    d = mx - mn
    if d == 0:
        return 0.0, 0.0, l
    s = d / (2 - mx - mn) if l > 0.5 else d / (mx + mn)
    if mx == r:
        h = (g - b) / d + (6 if g < b else 0)
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return (h * 60) % 360, s, l


# --- hex -----------------------------------------------------------------------

def parse_hex(s: str) -> tuple[float, float, float]:
    s = s.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError(f"bad hex color: {s!r}")
    return tuple(int(s[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def to_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(round(c * 255) for c in rgb))


# --- WCAG 2.1 contrast ---------------------------------------------------------

def relative_luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = (_srgb_to_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    la, lb = relative_luminance(a), relative_luminance(b)
    lo, hi = min(la, lb), max(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def contrast_grade(ratio: float) -> str:
    if ratio >= 7:
        return "AAA"
    if ratio >= 4.5:
        return "AA"
    if ratio >= 3:
        return "AA-large"
    return "fail"


# --- Palette -------------------------------------------------------------------

ANSI_NAMES = [
    "black", "red", "green", "yellow", "blue", "magenta", "cyan", "white",
    "bright-black", "bright-red", "bright-green", "bright-yellow",
    "bright-blue", "bright-magenta", "bright-cyan", "bright-white",
]

# XTERM / VGA defaults (same as xterm).
DEFAULT_PALETTE = [
    "000000", "cd0000", "00cd00", "cdcd00", "0000ee", "cd00cd", "00cdcd", "e5e5e5",
    "7f7f7f", "ff0000", "00ff00", "ffff00", "5c5cff", "ff00ff", "00ffff", "ffffff",
]

# xterm 256 cube levels and grays
CUBE_LEVELS = [0x00, 0x5F, 0x87, 0xAF, 0xD7, 0xFF]
GRAY_LEVELS = [8 + 10 * i for i in range(24)]

_XRES_LINE = re.compile(
    r"^\s*(?:[A-Za-z0-9_.-]*[.*])?(background|foreground|color(\d{1,2}))\s*:\s*(.+?)\s*$",
    re.IGNORECASE,
)


def parse_xresources(text: str) -> dict[str, str]:
    """Return {'0'..'15': hex, 'foreground': hex, 'background': hex} from Xresources text."""
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.split("!", 1)[0]
        m = _XRES_LINE.match(line)
        if not m:
            continue
        key, idx, val = m.group(1), m.group(2), m.group(3).strip()
        try:
            rgb = parse_xcolor(val)
        except ValueError:
            continue
        if idx is not None:
            try:
                n = int(idx)
            except ValueError:
                continue
            if 0 <= n <= 255:
                out[str(n)] = to_hex(rgb).lstrip("#")
        else:
            out[key] = to_hex(rgb).lstrip("#")
    return out


def parse_xcolor(val: str) -> tuple[float, float, float]:
    val = val.strip()
    if val.startswith("#"):
        return parse_hex(val)
    m = re.match(r"^rgb:([0-9a-fA-F]{1,4})/([0-9a-fA-F]{1,4})/([0-9a-fA-F]{1,4})$", val)
    if m:
        def ch(s: str) -> float:
            maxv = (1 << (4 * len(s))) - 1
            return int(s, 16) / maxv
        return ch(m.group(1)), ch(m.group(2)), ch(m.group(3))
    raise ValueError(f"unrecognized color: {val!r}")


@dataclass
class Palette:
    """16 ANSI colors as sRGB floats 0..1, plus optional fg/bg."""

    colors: list[tuple[float, float, float]]
    foreground: tuple[float, float, float] | None = None
    background: tuple[float, float, float] | None = None
    source: str = "default"

    @classmethod
    def default(cls) -> "Palette":
        return cls([parse_hex(f"#{h}") for h in DEFAULT_PALETTE],
                   parse_hex("#e5e5e5"), parse_hex("#000000"), "xterm-default")

    @classmethod
    def from_file(cls, path: str) -> "Palette":
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except FileNotFoundError as e:
            raise FileNotFoundError(f"palette file not found: {path}") from e
        parsed = parse_xresources(text)
        base = list(DEFAULT_PALETTE)
        missing = []
        for i in range(16):
            if str(i) in parsed:
                base[i] = parsed[str(i)]
            else:
                missing.append(i)
        fg = parse_hex("#" + parsed["foreground"]) if "foreground" in parsed else None
        bg = parse_hex("#" + parsed["background"]) if "background" in parsed else None
        src = path + (f" (missing indices: {','.join(map(str, missing))})" if missing else "")
        return cls([parse_hex("#" + h) for h in base], fg, bg, src)

    def resolve_fg(self):
        return self.foreground or self.colors[7]

    def resolve_bg(self):
        return self.background or self.colors[0]

    def name(self, i: int) -> str:
        return ANSI_NAMES[i]


# --- kitty remote control ---
#
# kitty exposes the *live* theme over a unix socket via `kitten @ get-colors`.
# Children of a kitty window get KITTY_LISTEN_ON pointing at that socket, so the
# bare `kitten @ get-colors` works there. When it is unset (e.g. invoked from
# outside kitty), fall back to probing the per-instance sockets under
# ~/.local/state/kitty, which is a best-effort convenience, not a contract.
#
# Xresources remains higher priority and the default fallback; kitty is used
# only when no Xresources file exists.

def _socket_live(path: str) -> bool:
    import socket as _socket
    try:
        s = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        s.settimeout(0.5)
        s.connect(path)
        s.close()
        return True
    except OSError:
        return False


_KITTY_COLOR_RE = re.compile(r"^(color[0-9]+|foreground|background)\s+(#[0-9a-fA-F]{6})\b", re.M)


def _kitty_candidates() -> list[str | None]:
    sock = os.environ.get("KITTY_LISTEN_ON")
    if sock:
        return [sock]
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    d = os.path.join(base, "kitty")
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    return [f"unix:{os.path.join(d, n)}" for n in names
            if n.startswith("kitty-") and _socket_live(os.path.join(d, n))]


def _parse_kitty_colors(text: str) -> Palette | None:
    found = {m.group(1): m.group(2) for m in _KITTY_COLOR_RE.finditer(text)}
    slots = [found.get(f"color{i}") for i in range(16)]
    if any(v is None for v in slots):
        return None
    fg, bg = found.get("foreground"), found.get("background")
    return Palette(
        [parse_hex(v) for v in slots],  # type: ignore[arg-type]
        parse_hex(fg) if fg else None,
        parse_hex(bg) if bg else None,
        "kitty (live theme)",
    )


def kitty_palette() -> Palette | None:
    """Return kitty's live theme, or None.

    Silent failure by design: any kitty/probe problem falls back to the
    Xresources / xterm-default path in load_palette().
    """
    import subprocess

    for sock in _kitty_candidates():
        cmd = ["kitten", "@"]
        if sock:
            cmd += ["--to", sock]
        cmd.append("get-colors")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=2.0)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if proc.returncode != 0:
            continue
        pal = _parse_kitty_colors(proc.stdout)
        if pal is not None:
            return pal
    return None



# --- ghostty -------------------------------------------------------------
#
# Ghostty has no remote-control socket for live colors. Its config is static
# text, and may use `theme = dark:...,light:...` selected by macOS appearance.
# `ghostty +show-config` resolves that for the current appearance, so we parse
# that. If the binary is not reachable or parsing fails, return None silently.

def _ghostty_bin() -> str | None:
    import shutil
    found = shutil.which("ghostty")
    if found:
        return found
    app = "/Applications/Ghostty.app/Contents/MacOS/ghostty"
    return app if os.path.exists(app) else None


_GHOSTTY_PALETTE_RE = re.compile(
    r"^palette\s*=\s*(\d{1,3})\s*=\s*(#[0-9a-fA-F]{6})\s*$", re.M
)
_GHOSTTY_PAIR_RE = re.compile(
    r"^(foreground|background)\s*=\s*(#[0-9a-fA-F]{6})\s*$", re.M
)
_GHOSTTY_COLORSPACE_RE = re.compile(
    r"^window-colorspace\s*=\s*([A-Za-z0-9_-]+)\s*$", re.M
)


def _parse_ghostty_show_config(text: str) -> Palette | None:
    slots_map = dict((int(i), h) for i, h in _GHOSTTY_PALETTE_RE.findall(text))
    pairs = dict(_GHOSTTY_PAIR_RE.findall(text))
    # Ghostty interprets configured color values in `window-colorspace`
    # (default sRGB). If set to display-p3, convert, mirroring iTerm2 handling.
    if m := _GHOSTTY_COLORSPACE_RE.search(text):
        space = m.group(1).strip().lower()
    else:
        space = "srgb"
    is_p3 = space == "display-p3"

    def conv(h: str):
        rgb = parse_hex(h)
        return _p3_to_srgb(rgb) if is_p3 else rgb

    slots = [slots_map.get(i) for i in range(16)]
    if any(v is None for v in slots):
        return None
    return Palette(
        [conv(v) for v in slots],  # type: ignore[arg-type]
        conv(pairs["foreground"]) if "foreground" in pairs else None,
        conv(pairs["background"]) if "background" in pairs else None,
        "ghostty (show-config)" + (" (display-p3)" if is_p3 else ""),
    )


def ghostty_palette() -> Palette | None:
    bin_ = _ghostty_bin()
    if not bin_:
        return None
    import subprocess

    try:
        proc = subprocess.run(
            [bin_, "+show-config", "--no-pager"],
            capture_output=True, text=True, timeout=3.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return _parse_ghostty_show_config(proc.stdout)


# --- iTerm2 ------------------------------------------------------------------
#
# iTerm2 stores profile colors in com.googlecode.iterm2.plist under
# "New Bookmarks". We resolve "Default Bookmark Guid" and read that profile's
# Ansi 0..15 Color plus Foreground/Background. Each entry is a dict of
# 0..1 float components plus a "Color Space" tag ("P3", "sRGB", "Calibrated",
# "Device RGB", ...). iTerm2's own defaults are Display P3, so components must
# be converted from P3 to sRGB; passing them through shifts saturated channel
# values by up to ~0.3. Values with a "(Light)"/"(Dark)" suffix override the
# base value when the appearance matches.

_ITERM_PLIST = os.path.expanduser("~/Library/Preferences/com.googlecode.iterm2.plist")

# Display-P3 (D65) -> CIE XYZ -> sRGB (D65)
_P3_TO_XYZ = (
    (0.4865709486, 0.2656676932, 0.1982172852),
    (0.2289745641, 0.6917385218, 0.0792869141),
    (0.0000000000, 0.0451133819, 1.0439443689),
)
_XYZ_TO_SRGB = (
    ( 3.2404542, -1.5371385, -0.4985314),
    (-0.9692660,  1.8760108,  0.0415560),
    ( 0.0556434, -0.2040259,  1.0572252),
)


def _p3_to_srgb(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = (_srgb_to_linear(c) for c in rgb)
    x = sum(_P3_TO_XYZ[0][i] * v for i, v in enumerate((r, g, b)))
    y = sum(_P3_TO_XYZ[1][i] * v for i, v in enumerate((r, g, b)))
    z = sum(_P3_TO_XYZ[2][i] * v for i, v in enumerate((r, g, b)))
    out = []
    for row in _XYZ_TO_SRGB:
        out.append(_linear_to_srgb(row[0] * x + row[1] * y + row[2] * z))
    return out[0], out[1], out[2]


def _iterm_appearance() -> str:
    """macOS appearance is Light when the AppleInterfaceStyle key is absent.

    iTerm2's automatic appearance follows the system setting the same way;
    a missing key means Light (the key is only written when Dark is on).
    """
    import subprocess

    try:
        proc = subprocess.run(
            ["defaults", "read", "-g", "AppleInterfaceStyle"],
            capture_output=True, text=True, timeout=1.0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "light"
    if proc.returncode != 0:
        return "light"
    return "dark" if proc.stdout.strip().lower() == "dark" else "light"


def _iterm_component(entry) -> tuple[float, float, float] | None:
    try:
        rgb = (
            float(entry["Red Component"]),
            float(entry["Green Component"]),
            float(entry["Blue Component"]),
        )
    except (KeyError, TypeError, ValueError):
        return None
    space = str(entry.get("Color Space", "sRGB")).strip().lower()
    if space == "p3":
        return _p3_to_srgb(rgb)
    if space in {"srgb", "calibrated", "device", "genericrgb", "browser"}:
        return tuple(min(1.0, max(0.0, c)) for c in rgb)
    # Unknown space: pass through rather than guess a transform.
    return tuple(min(1.0, max(0.0, c)) for c in rgb)


def _iterm_color(profile: dict, key: str, appearance: str):
    """Pick the appearance-specific variant, else the unsuffixed base."""
    for candidate in (f"{key} ({appearance.capitalize()})", key):
        entry = profile.get(candidate)
        if isinstance(entry, dict):
            rgb = _iterm_component(entry)
            if rgb is not None:
                return rgb
    return None


def iterm2_palette() -> Palette | None:
    if not os.path.exists(_ITERM_PLIST):
        return None
    import plistlib

    try:
        with open(_ITERM_PLIST, "rb") as fh:
            data = plistlib.load(fh)
    except Exception:
        return None
    bookmarks = [b for b in (data.get("New Bookmarks") or []) if isinstance(b, dict)]
    if not bookmarks:
        return None
    guid = data.get("Default Bookmark Guid")
    profile = next((b for b in bookmarks if b.get("Guid") == guid), None) if guid else None
    if profile is None:
        profile = bookmarks[0]
    appearance = _iterm_appearance()
    slots = [_iterm_color(profile, f"Ansi {i} Color", appearance) for i in range(16)]
    if any(v is None for v in slots):
        return None
    fg = _iterm_color(profile, "Foreground Color", appearance)
    bg = _iterm_color(profile, "Background Color", appearance)
    return Palette(
        list(slots),
        fg,
        bg,
        f"iterm2 ({appearance} {profile.get('Name', 'profile')})",
    )


# --- terminal autodetection ---------------------------------------------------

def _terminal_kind() -> str | None:
    tp = (os.environ.get("TERM_PROGRAM") or "").lower()
    if tp in {"ghostty", "iterm.app", "iterm2"}:
        return {"ghostty": "ghostty", "iterm.app": "iterm2", "iterm2": "iterm2"}[tp]
    if tp == "kitty" or os.environ.get("KITTY_WINDOW_ID"):
        return "kitty"
    return None


def _terminal_palette(kind: str):
    if kind == "kitty":
        return kitty_palette()
    if kind == "ghostty":
        return ghostty_palette()
    if kind == "iterm2":
        return iterm2_palette()
    return None


def load_palette(path: str | None, use_default: bool) -> Palette:
    if use_default:
        return Palette.default()
    if path:
        return Palette.from_file(os.path.expanduser(path))
    default = os.path.expanduser("~/.Xresources")
    if os.path.exists(default):
        return Palette.from_file(default)
    kind = _terminal_kind()
    if kind is not None:
        pal = _terminal_palette(kind)
        if pal is not None:
            return pal
    for candidate in ("kitty", "ghostty", "iterm2"):
        if candidate == kind:
            continue
        pal = _terminal_palette(candidate)
        if pal is not None:
            return pal
    return Palette.default()


# --- 256-color tables ----------------------------------------------------------

def xterm_256() -> list[tuple[float, float, float]]:
    out = [parse_hex(f"#{h}") for h in DEFAULT_PALETTE]
    for r in CUBE_LEVELS:
        for g in CUBE_LEVELS:
            for b in CUBE_LEVELS:
                out.append((r / 255, g / 255, b / 255))
    for v in GRAY_LEVELS:
        out.append((v / 255, v / 255, v / 255))
    return out


def derived_256(pal: Palette) -> list[tuple[float, float, float]]:
    """Derived 256 palette: trilinear OKLab interpolation between the palette's
    eight corner colors (black, red, green, yellow, blue, magenta, cyan, white).

    Corners map to (r,g,b) bits: 000=color0, 100=color1, 010=color2, 110=color3,
    001=color4, 101=color5, 011=color6, 111=color15.
    """
    c = pal.colors
    anchors = [
        rgb_to_oklab(*c[0]),   # 000
        rgb_to_oklab(*c[1]),   # 100
        rgb_to_oklab(*c[2]),   # 010
        rgb_to_oklab(*c[3]),   # 110
        rgb_to_oklab(*c[4]),   # 001
        rgb_to_oklab(*c[5]),   # 101
        rgb_to_oklab(*c[6]),   # 011
        rgb_to_oklab(*c[15]),  # 111
    ]

    def corner(bit: int) -> tuple[float, float, float]:
        return anchors[bit]

    def lerp(a: float, b: float, t: float) -> float:
        return a + (b - a) * t

    out: list[tuple[float, float, float]] = list(c[:16])
    for ri in range(6):
        for gi in range(6):
            for bi in range(6):
                tr, tg, tb = ri / 5, gi / 5, bi / 5

                def mix(axis_vals: list[float]) -> float:
                    # trilinear over corners; axis order r,g,b
                    v000, v100, v010, v110, v001, v101, v011, v111 = axis_vals
                    c00 = lerp(v000, v100, tr)
                    c10 = lerp(v010, v110, tr)
                    c01 = lerp(v001, v101, tr)
                    c11 = lerp(v011, v111, tr)
                    c0 = lerp(c00, c10, tg)
                    c1 = lerp(c01, c11, tg)
                    return lerp(c0, c1, tb)

                L = mix([corner(i)[0] for i in range(8)])
                a = mix([corner(i)[1] for i in range(8)])
                b = mix([corner(i)[2] for i in range(8)])
                out.append(oklab_to_rgb(L, a, b))
    # grays: 24-step ramp from color0 to color15 in OKLab
    g0, g15 = rgb_to_oklab(*c[0]), rgb_to_oklab(*c[15])
    for i in range(24):
        t = (i + 1) / 25
        L = lerp(g0[0], g15[0], t)
        a = lerp(g0[1], g15[1], t)
        b = lerp(g0[2], g15[2], t)
        out.append(oklab_to_rgb(L, a, b))
    return out


def format_color(rgb: tuple[float, float, float], fmt: str) -> str:
    if fmt == "hex":
        return to_hex(rgb)
    if fmt == "rgb":
        return "rgb({}, {}, {})".format(*(round(c * 255) for c in rgb))
    if fmt == "rgb-255":
        return "{} {} {}".format(*(round(c * 255) for c in rgb))
    if fmt in ("hsl", "hsl-css"):
        h, s, l = rgb_to_hsl(*rgb)
        if fmt == "hsl":
            return f"hsl({h:.0f} {s * 100:.0f}% {l * 100:.0f}%)"
        return f"hsl({h:.0f}, {s * 100:.0f}%, {l * 100:.0f}%)"
    if fmt == "oklab":
        L, a, b = rgb_to_oklab(*rgb)
        return f"oklab({L:.4f} {a:.4f} {b:.4f})"
    if fmt == "oklch":
        L, a, b = rgb_to_oklab(*rgb)
        L, C, H = oklab_to_oklch(L, a, b)
        return f"oklch({L:.4f} {C:.4f} {H:.1f})"
    raise ValueError(f"unknown format: {fmt}")
