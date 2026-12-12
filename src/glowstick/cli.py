"""glowstick: crunchbang-era ANSI color and art scripts, as a single command."""

from __future__ import annotations

import argparse
import os
import random
import shutil
import subprocess
import sys
from importlib import resources

from . import __version__
from ._data import ART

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

    return p


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()

    # Shorthand: `glowstick <name>` means `glowstick show <name>`,
    # so `uvx glowstick colortest` works as expected.
    commands = {"list", "random", "all", "show", "-h", "--help", "--version"}
    if argv and argv[0] not in commands and not argv[0].startswith("-"):
        if argv[0] in ART:
            argv = ["show", *argv]
        else:
            parser.error(f"unknown artwork or command: {argv[0]!r} (try `glowstick list`)")

    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
