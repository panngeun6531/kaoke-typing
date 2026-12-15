# Kaoke Typing

A romanized ("karaoke") Lao input method built on RIME: type Lao the way people
write it in chat (`sabaidi`) and get Lao script (ສະບາຍດີ).

This repository holds the Lao dictionary builder, the RIME schema and their tests.

[![CI](https://github.com/panngeun6531/kaoke-typing/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/panngeun6531/kaoke-typing/actions/workflows/ci.yml)

- Repository: https://github.com/panngeun6531/kaoke-typing
- Weasel fork (frontend): https://github.com/panngeun6531/kaoke-weasel (branch `kaoke`)
- `weasel/` is a git submodule; fetch it with `git submodule update --init weasel`.

- Design spec: [docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md](docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md)
- Plan 1 (dictionary and schema): [docs/superpowers/plans/2026-12-14-plan1-lao-dictionary-and-schema.md](docs/superpowers/plans/2026-12-14-plan1-lao-dictionary-and-schema.md)
- Guide for the Lao helper filling the golden set: [docs/helpers/golden-guide.md](docs/helpers/golden-guide.md)

Try typing (needs `librime/`, see `tools/get_librime.ps1`):

    .venv\Scripts\python.exe tools/try_typing.py sabaidi khrit   # candidates per word
    .venv\Scripts\python.exe tools/try_typing.py                 # interactive; empty line quits

Licensed under GPL-3.0 (see `LICENSE`).
