"""glowstick: crunchbang-era ANSI color and art scripts, as a single command."""

from __future__ import annotations

import argparse
import random
import shutil
import subprocess
import sys
from importlib import resources

from . import __version__
from . import palette as _p
from ._data import ART
from .color import (
    Palette,
    contrast_grade,
    contrast_ratio,
    derived_256,
    load_palette,
    xterm_256,
    ANSI_NAMES,
    to_hex,
    format_color,
)

ANIMATED = {name for name, (_, animated, _) in ART.items() if animated}


def _data_path(name: str) -> str:
    return str(resources.files("glowstick.data") / name)


def _program(kind: str) -> list[str] | None:
    if kind == "sh":
        return ["sh"]
    if kind == "bash":
        return ["bash"]
    if kind == "python":
        return [sys.executable]
    return None


def run(name: str, args: list[str], *, interactive: bool = False) -> int:
    kind, animated, _ = ART[name]
    path = _data_path(name)
    if kind == "dump":
        if args:
            print(f"glowstick: {name} takes no arguments", file=sys.stderr)
            return 2
        with open(path, "rb") as fh:
            shutil.copyfileobj(fh, sys.stdout.buffer)
        return 0

    prog = _program(kind)
    assert prog is not None
    if shutil.which(prog[0]) is None:
        print(f"glowstick: required interpreter not found on PATH: {prog[0]}", file=sys.stderr)
        return 127

    cmd = [*prog, path, *args]
    if interactive:
        return subprocess.call(cmd)
    # Non-interactive runs must not hang on input.
    return subprocess.call(cmd, stdin=subprocess.DEVNULL)


def cmd_list(_args: argparse.Namespace) -> int:
    width = max(len(name) for name in ART)
    for name in sorted(ART):
        _, animated, desc = ART[name]
        marker = " (animated)" if animated else ""
        print(f"{name.ljust(width)}  {desc}{marker}")
    return 0


def _pick_pool(include_animated: bool) -> list[str]:
    return sorted(n for n in ART if include_animated or n not in ANIMATED)


def cmd_random(args: argparse.Namespace) -> int:
    pool = _pick_pool(args.animated)
    return run(random.choice(pool), [], interactive=False)


def cmd_all(args: argparse.Namespace) -> int:
    pool = _pick_pool(args.animated)
    for i, name in enumerate(pool):
        if i:
            print()
        print(f"\033[1;36m── {name} " + "─" * max(0, 60 - len(name)) + "\033[0m")
        run(name, [], interactive=False)
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    animated = ART[args.name][1]
    if animated and not sys.stdin.isatty():
        print(f"glowstick: {args.name} is animated and needs a terminal (stdin is not a tty)",
              file=sys.stderr)
        return 2
    return run(args.name, args.args, interactive=animated)


def _palette(args) -> Palette:
    return load_palette(getattr(args, "file", None), getattr(args, "default", False))


def _add_palette_args(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--file", metavar="PATH", help="Xresources-style palette file (default: ~/.Xresources)")
    sp.add_argument("--default", action="store_true", help="use built-in xterm default palette")


def cmd_palette_list(args: argparse.Namespace) -> int:
    pal = _palette(args)
    if args.format == "swatches":
        _p.render_swatches(pal, sys.stdout)
        return 0
    if args.format == "grid":
        _p.render_grid(pal, sys.stdout)
        return 0
    return _p.export(pal, args.format, sys.stdout)


def cmd_palette_256(args: argparse.Namespace) -> int:
    pal = _palette(args)
    colors = derived_256(pal) if args.derived else xterm_256()
    src = "derived from palette" if args.derived else "xterm standard"
    if args.format == "text":
        # The stock xterm cube maps 1:1 onto SGR 48;5;n so the terminal decides the colors.
        # A derived cube has no SGR indices, so render it as truecolor.
        _p.render_256(colors, sys.stdout, terminal_indexed=not args.derived)
        return 0
    if args.format == "json":
        import json

        json.dump([to_hex(c) for c in colors], sys.stdout, indent=0)
        sys.stdout.write("\n")
        return 0
    print(f"source: {src} ({len(colors)} colors)", file=sys.stderr)
    for i, c in enumerate(colors):
        print(f"{i:>3} {format_color(c, args.format)}")
    return 0


def cmd_palette_contrast(args: argparse.Namespace) -> int:
    from .color import parse_hex

    pal = _palette(args)
    fg = parse_hex(args.foreground) if args.foreground else pal.resolve_fg()
    bg = parse_hex(args.background) if args.background else pal.resolve_bg()
    if args.vs == "all":
        print(f"bg {to_hex(bg)}")
        for i, c in enumerate(pal.colors):
            r = contrast_ratio(c, bg)
            print(f"{ANSI_NAMES[i]:<15} {to_hex(c)}  {r:5.2f}  {contrast_grade(r)}")
        r = contrast_ratio(fg, bg)
        print(f"{'(foreground)':<15} {to_hex(fg)}  {r:5.2f}  {contrast_grade(r)}")
        return 0
    r = contrast_ratio(fg, bg)
    print(f"{to_hex(fg)} on {to_hex(bg)}: {r:.2f} ({contrast_grade(r)})")
    return 0 if r >= 4.5 else 1


def cmd_palette_check(args: argparse.Namespace) -> int:
    return _p.check(_palette(args), sys.stdout)


def cmd_export(args: argparse.Namespace) -> int:
    pal = _palette(args)
    exporter = _p.EXPORTERS[args.target]
    sys.stdout.write(exporter(pal))
    return 0


def cmd_gradient(args: argparse.Namespace) -> int:
    try:
        return _p.gradient(args.from_color, args.to_color, args.steps, sys.stdout,
                           space=args.space)
    except ValueError as e:
        print(f"glowstick: {e}", file=sys.stderr)
        return 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="glowstick",
        description="crunchbang-era ANSI color and art scripts.",
    )
    p.add_argument("--version", action="version", version=f"glowstick {__version__}")
    sub = p.add_subparsers(dest="command")

    sub.add_parser("list", help="list available artworks").set_defaults(func=cmd_list)

    p_random = sub.add_parser("random", help="run a random artwork")
    p_random.add_argument("--animated", action="store_true",
                          help="include animated/interactive artworks in the pool")
    p_random.set_defaults(func=cmd_random)

    p_all = sub.add_parser("all", help="run every artwork in turn")
    p_all.add_argument("--animated", action="store_true",
                       help="include animated artworks (they will block)")
    p_all.set_defaults(func=cmd_all)

    p_show = sub.add_parser("show", help="run one artwork by name")
    p_show.add_argument("name", choices=sorted(ART))
    p_show.add_argument("args", nargs=argparse.REMAINDER,
                        help="arguments passed through to the artwork")
    p_show.set_defaults(func=cmd_show)

    p_list_args = argparse.ArgumentParser(add_help=False)
    p_list_args.add_argument("--format", default="swatches",
                             choices=["swatches", "grid", "hex", "rgb", "hsl", "oklch", "oklab",
                                      "json", "yaml", "css", "css-oklch", "scss"])
    _add_palette_args(p_list_args)

    # `glowstick palette` with no subcommand renders the swatch list; the options
    # live on the parent too so `glowstick palette --format json` works.
    p_pal = sub.add_parser("palette", help="show or export the 16-color palette",
                           parents=[p_list_args])
    p_pal.set_defaults(func=cmd_palette_list)
    pal_sub = p_pal.add_subparsers(dest="palette_cmd")

    p_list = pal_sub.add_parser("list", help="render or export the palette",
                                parents=[p_list_args])
    p_list.set_defaults(func=cmd_palette_list)

    p_256 = pal_sub.add_parser("256", help="print the 256-color cube")
    p_256.add_argument("--derived", action="store_true",
                       help="derive the cube from the palette (trilinear OKLab) instead of xterm defaults")
    p_256.add_argument("--format", default="text", choices=["text", "hex", "rgb", "hsl", "oklch", "oklab", "json"])
    _add_palette_args(p_256)
    p_256.set_defaults(func=cmd_palette_256)

    p_con = pal_sub.add_parser("contrast", help="WCAG 2.1 contrast ratio")
    p_con.add_argument("foreground", nargs="?", help="hex color (default: palette fg)")
    p_con.add_argument("background", nargs="?", help="hex color (default: palette bg)")
    p_con.add_argument("--vs", choices=["bg", "all"], default="bg",
                       help="'bg' prints a single ratio; 'all' prints every palette color on bg")
    _add_palette_args(p_con)
    p_con.set_defaults(func=cmd_palette_contrast)

    p_check = pal_sub.add_parser("check", help="lint the palette (duplicates, fg/bg contrast)")
    _add_palette_args(p_check)
    p_check.set_defaults(func=cmd_palette_check)

    p_exp = sub.add_parser("export", help="emit a terminal emulator theme")
    p_exp.add_argument("target", choices=sorted(_p.EXPORTERS), help="output format")
    _add_palette_args(p_exp)
    p_exp.set_defaults(func=cmd_export)

    p_grad = sub.add_parser("gradient", help="render an ANSI gradient between two colors")
    p_grad.add_argument("from_color", help="start color (hex, rgb(...), oklch(...))")
    p_grad.add_argument("to_color", help="end color")
    p_grad.add_argument("--steps", type=int, default=48)
    p_grad.add_argument("--space", choices=["oklab", "rgb"], default="oklab")
    p_grad.set_defaults(func=cmd_gradient)

    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()

    # Shorthand: `glowstick <name>` means `glowstick show <name>`,
    # so `uvx glowstick colortest` works as expected.
    commands = {"list", "random", "all", "show", "palette", "export", "gradient",
                "-h", "--help", "--version"}
    if argv and argv[0] not in commands and not argv[0].startswith("-"):
        if argv[0] in ART:
            argv = ["show", *argv]
        else:
            parser.error(f"unknown artwork or command: {argv[0]!r} (try `glowstick list`)")

    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 0
    try:
        return func(args)
    except BrokenPipeError:
        # stdout closed by downstream consumer (e.g. `| head`)
        try:
            sys.stdout.close()
        except Exception:
            pass
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
