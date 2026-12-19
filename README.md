# glowstick

CrunchBang-era ANSI color and terminal art scripts, plus a zero-dependency
terminal color toolkit: palette inspection, 256-color cubes, WCAG contrast,
and terminal-emulator theme export.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/saforem2/glowstick/main/docs/glowstick-dark.png">
    <img alt="glowstick colortest, ghosts, alpha and fade output" src="https://raw.githubusercontent.com/saforem2/glowstick/main/docs/glowstick-light.png" width="500">
  </picture>
</p>

```bash
uvx glowstick list          # every artwork
uvx glowstick random        # run a random one
uvx glowstick colortest     # run one by name
uvx glowstick palette       # show your 16 ANSI colors
```

Or install it:

```bash
uv tool install glowstick
glowstick --help
```

## Artwork commands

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

## Color commands

`glowstick` picks a palette in this order:

1. `--file PATH` (explicit Xresources-style file), if given;
2. `~/.Xresources`, if it exists (`*color0` … `*color15`, optional `foreground`/`background`);
3. the live theme of the terminal you are running in, when we can detect it:
   - **kitty** — via `kitten @ get-colors`; uses `$KITTY_LISTEN_ON` when set (i.e. when running
     inside kitty), otherwise probes any live sockets under `~/.local/state/kitty/kitty-*` in name order;
   - **Ghostty** — via `ghostty +show-config --no-pager`, which resolves `theme = dark:…,light:…`;
   - **iTerm2** — the default profile (`New Bookmarks` → `Default Bookmark Guid`) from
     `~/Library/Preferences/com.googlecode.iterm2.plist`, reading its `Ansi N Color` /
     `Foreground|Background Color` (and the `(Dark)`/`(Light)` variants when present);
   `$TERM_PROGRAM` selects which one to try first; when unset or unrecognized, all live
   alternatives are probed in the order kitty → Ghostty → iTerm2;
4. the built-in xterm defaults.

`--default` forces the xterm defaults regardless. Detection is silent on any failure —
missing binary, unreachable socket, unparseable config/plist — and falls through to the
next source. Detection only affects the hex/palette values; the swatch renderers always
paint with the terminal's own SGR slots and need no palette lookup. Missing entries in a
palette file still fall back to xterm defaults.

### `glowstick palette` / `glowstick palette list`

The swatch renderers paint with terminal ANSI escapes (`40`–`47` / `100`–`107` for
the 16 colors, `48;5;n` for the 256 cube), so the cells show whatever colors your
terminal/theme maps those slots to — the same colors the artwork scripts get. The
hex/contrast/export formats use the palette resolved above (`--default` forces xterm),
since there is no ANSI escape for a hex value.

```bash
glowstick palette                 # color swatches (SGR 40-47/100-107)
glowstick palette --format grid   # two rows of ANSI blocks
glowstick palette --format hex|rgb|hsl|oklch|oklab   # name<TAB>value lines
glowstick palette --format json
glowstick palette --format yaml
glowstick palette --format css         # :root { --color-…; color-scheme: dark }
glowstick palette --format css-oklch   # same, with oklch(L C H) values
glowstick palette --format scss
```

### `glowstick palette 256`

Print the 256-color table.

```bash
glowstick palette 256                  # standard xterm cube + grays (SGR 48;5;n)
glowstick palette 256 --derived        # derived from your palette via OKLab trilinear
                                       # interpolation over the 8 corner colors
                                       # (rendered as 24-bit color; there is no SGR index for it)
glowstick palette 256 --format hex     # hex | rgb | hsl | oklch | oklab | json
```

`--derived` is not a standard — it is a deterministic derivation from your 16
colors (black/red/green/yellow/blue/magenta/cyan/white as the eight corners of
an RGB cube, interpolated in OKLab), useful for generating a matching cube for
terminals that only accept 16-color palettes.

### `glowstick palette contrast`

WCAG 2.1 contrast ratios (not APCA).

```bash
glowstick palette contrast                 # fg on bg
glowstick palette contrast '#ff00aa'     # that color vs palette bg
glowstick palette contrast '#fff' '#000' # two hex colors
glowstick palette contrast --vs all        # every palette color vs bg
```

Exits 1 when the single pair is below AA (4.5).

### `glowstick palette check`

Lint the palette: duplicate colors, a bright entry identical to its normal
twin, and fg/bg contrast. Exits 1 if any problem is found.

### `glowstick export <target>`

Emit a theme snippet for a terminal emulator from the same palette:

```bash
glowstick export kitty      # kitty.conf color lines
glowstick export alacritty  # alacritty.toml [colors.*] sections
glowstick export wezterm    # wezterm.lua colors table
glowstick export ghostty    # ghostty `palette = N=#rrggbb` lines
```

### `glowstick gradient FROM TO`

Render an ANSI gradient strip in the terminal. Interpolates in OKLab by
default; `--space rgb` for plain RGB.

```bash
glowstick gradient '#ff0088' '#00ffcc' --steps 64
glowstick gradient 'oklch(0.7 0.2 30)' 'oklch(0.7 0.2 300)'
```

Accepted color literals: `#rgb`, `#rrggbb`, `rgb(…)`, `oklab(…)`, `oklch(…)`
(percent lightness allowed in `oklch()`).

## Requirements

Python ≥ 3.9, plus `sh` and `bash` on `PATH` (any POSIX system). `hex` and
`hex-block` read colors from `~/.Xresources` and print empty color columns if
it is missing. No third-party Python dependencies.

## Provenance and license

The artwork files under `glowstick/data/` are unmodified copies of
ANSI-color/art shell scripts collected from the CrunchBang Linux community,
archlinux/nixers forums, and various forum posts circa 2009–2013. Authorship is
recorded in the header comments of each file and summarized in `NOTICE`. They
are redistributed as-is, with attribution, under the original authors' terms.

The `glowstick` wrapper code (CLI, packaging, color math) is MIT licensed.
See `LICENSE`.

## Releases

Releases are automated. Every PR needs exactly one release label:
`release:patch`, `release:minor`, `release:major`, or `release:skip`.
Merging into `main` (with a merge commit, not squash) triggers
`.github/workflows/release.yml`, which bumps the version from
`src/glowstick/__init__.py` via hatch, prepends to `CHANGELOG.md`, tags `vX.Y.Z`,
pushes atomically, creates a GitHub release, builds the distributions, and
publishes to PyPI via trusted publishing (environment: `pypi`).

A run releases everything merged since the last `v*` tag at the highest bump
level among those PRs' labels. If every PR in the range is `release:skip`, no
release happens. PRs must not merge with missing or conflicting release
labels.

To cut a release by hand (only if the workflow is unavailable):

```bash
hatch version patch   # or minor/major
hatch build
```
