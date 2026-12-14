# Agent notes for glowstick

- Use merge commits, not squash or rebase, when merging PRs into `main`. The
  release workflow parses `git log --first-parent` subjects for PR numbers to
  decide what to release and how to bump.
- Every PR needs exactly one release label: `release:patch`,
  `release:minor`, `release:major`, or `release:skip`.
- Version lives in `src/glowstick/__init__.py` (`__version__`); hatch reads it
  via `[tool.hatch.version]`. Do not add a static `version` to `pyproject.toml`.
- `CHANGELOG.md` is prepended by the release workflow; don't reorder past
  entries by hand.
- Keep commits atomic and well-titled; each commit subject becomes a changelog
  bullet.
- Artwork files under `src/glowstick/data/` are third-party crunchbang-era
  scripts: keep them byte-identical to upstream except where `NOTICE`
  documents a change.
