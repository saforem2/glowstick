"""Artwork manifests: how each bundled script should be run."""

from __future__ import annotations

# kind: how to execute the bundled file
#   "sh"     - sh <file>
#   "bash"   - bash <file>
#   "python" - <sys.executable> <file>
#   "dump"   - print file contents verbatim (not executable; a raw ANSI capture)
#
# animated: runs forever or until a keypress; excluded from `all`/`random`
#           unless explicitly requested.
#
# desc: one-line summary shown by `glowstick list`.

ART = {
    "alpha":               ("sh",     False, "ANSI color table (Ivo)"),
    "arch":                ("sh",     False, "Arch Linux logo (Ivo)"),
    "bars":                ("bash",   False, "Simple color bars"),
    "blocks1":             ("bash",   False, "Two rows of color blocks"),
    "blocks2":             ("sh",     False, "Shaded block color chart (ed209)"),
    "bloks":               ("bash",   False, "Blok blocks color chart"),
    "colorbars":           ("sh",     False, "SMPTE color bars in sh"),
    "colortest":           ("bash",   False, "8x17 fg/bg color grid (Daniel Crisman)"),
    "colortest-slim":      ("bash",   False, "Compact color grid (machinebacon)"),
    "colorview":           ("bash",   False, "256-color spectrum view"),
    "colorwheel":          ("sh",     False, "ANSI color wheel (baskerville)"),
    "crowns":              ("dump",   False, "Crowns (raw ANSI capture)"),
    "crunch":              ("sh",     False, "\u201ccrunch\u201d crunchbang banner"),
    "crunchbang":          ("sh",     False, "CrunchBang logo"),
    "crunchbang-mini":     ("sh",     False, "Small CrunchBang logo"),
    "darthvader":          ("sh",     False, "Darth Vader helmet"),
    "dna":                 ("bash",   False, "DNA double helix"),
    "dotx":                ("bash",   False, "Two rows of colored dots"),
    "elfman":              ("sh",     False, "Elf man"),
    "faces":               ("sh",     False, "Faces"),
    "fade":                ("sh",     False, "Color fade gradient"),
    "ghosts":              ("bash",   False, "Ghosts"),
    "guns":                ("bash",   False, "Guns"),
    "hex":                 ("bash",   False, "Hex colors from ~/.Xresources"),
    "hex-block":           ("bash",   False, "Hex color blocks from ~/.Xresources"),
    "illumina":            ("sh",     False, "Illumina logo (venam)"),
    "jangofett":           ("sh",     False, "Jango Fett"),
    "monster":             ("sh",     False, "Monster (gutterslob)"),
    "mouseface":           ("sh",     False, "Mouse face (Ivo)"),
    "mouseface2":          ("sh",     False, "Mouse face, variant"),
    "pacman":              ("bash",   False, "Pac-man"),
    "panes":               ("bash",   False, "Panes (GekkoP)"),
    "pinguco":             ("sh",     False, "Pinguco penguin (lantlos)"),
    "pipes1":              ("bash",   True,  "Animated pipes screensaver (interactive)"),
    "pipes2":              ("bash",   True,  "Animated pipes screensaver, box-char style (interactive)"),
    "pipes2-slim":         ("bash",   True,  "pipes2, slim variant (animated)"),
    "pukeskull":           ("sh",     False, "Puke skull"),
    "rails":               ("sh",     False, "Rails logo"),
    "rally-x":             ("bash",   False, "Rally-X"),
    "rupees":              ("sh",     False, "Rupee rain"),
    "space-invaders":      ("bash",   False, "Space Invaders"),
    "spectrum":            ("bash",   False, "Rainbow spectrum bars"),
    "square":              ("sh",     False, "Square spiral"),
    "tanks":               ("sh",     False, "Tanks"),
    "thebat":              ("bash",   False, "The bat"),
    "thebat2":             ("sh",     False, "The bat, variant"),
    "tiefighter1":         ("sh",     False, "TIE fighter"),
    "tiefighter1-no-invo": ("sh",     False, "TIE fighter, no inverted colors"),
    "tiefighter1row":      ("sh",     False, "TIE fighter, single row"),
    "tiefighter2":         ("sh",     False, "TIE fighter, variant 2"),
    "unowns":           ("python", False, "Unown Pokemon (actionless)"),
    "zwaves":              ("bash",   False, "Z waves"),
}
