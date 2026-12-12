# glowstick

CrunchBang-era ANSI color and terminal art scripts, packaged as a single
zero-dependency command.

```bash
uvx glowstick list          # every artwork
uvx glowstick random        # run a random one
uvx glowstick colortest     # run one by name
uvx glowstick all           # print them all in sequence
```

Or install it:

```bash
uv tool install glowstick
glowstick --help
```

## Commands

| Command | Description |
| --- | --- |
| `glowstick list` | List all artworks with a one-line description |
| `glowstick random` | Run a random (non-animated) artwork |
| `glowstick random --animated` | Include animated artworks in the pool |
| `glowstick all` | Run every non-animated artwork in turn |
| `glowstick all --animated` | Include animated artworks (they block until keypress) |
| `glowstick <name> [args...]` | Run one artwork; extra args go to the underlying script |
| `glowstick show <name>` | Explicit form of the above |

Animated artworks (`pipes1`, `pipes2`, `pipes2-slim`) need a terminal; they wait
for a keypress and are never picked by `random` or `all` unless `--animated` is
passed.

## Requirements

Python ≥ 3.9, plus `sh` and `bash` on `PATH` (any POSIX system). `hex` and
`hex-block` read colors from `~/.Xresources` and print empty color columns if
it is missing. Nothing else is required — no third-party dependencies.

## Provenance and license

The artwork files under `glowstick/data/` are unmodified copies of
ANSI-color/art shell scripts collected from the CrunchBang Linux community,
archlinux/nixers forums, and various forum posts circa 2009–2013. Authorship is
recorded in the header comments of each file and summarized in `NOTICE`. They
are redistributed as-is, with attribution, under the original authors' terms.

The `glowstick` wrapper code (CLI, packaging) is MIT licensed. See `LICENSE`.
