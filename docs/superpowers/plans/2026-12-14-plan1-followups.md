# Plan 1 — follow-ups and carry-overs

Recorded at the end of Plan 1 execution (branch feat/plan1-dictionary). Lao helper decisions are tracked separately in docs/helpers/open-items.md.

## Must carry into Plan 2 (Weasel fork + installer)

- Installer must ship `schema/lao_karaoke_abbrev.schema.yaml` (listed under `schema/dependencies`); without it chat abbreviations silently do nothing.
- Ship the licence notices from `dict-builder/sources/LICENSES.md` and `dict-builder/sources/licenses/` with `lao_karaoke.dict.yaml`.
- Never ship `rime-work/` or the rime-prelude files fetched for tests.
- Agree ownership of `default.custom.yaml` with Plan 3 (Kaoke Settings): merge, never overwrite.
  - Decided: `default.custom.yaml` is not shipped; the generated `default.yaml` (`tools/prelude.py: make_default_yaml`) is used in both tests and the installer.

## Deferred minor findings (triaged "can wait" by the final review)

- Task 1: minor (deferred): header-less/empty TSV loads silently as zero rows
- Task 1: minor (deferred): untested paths (bad override code, non-Lao word in boost/overrides, too-few-columns)
- Task 1: minor (deferred): _DICT_CODE_RE uses re.match + $ (accepts trailing \n) — use fullmatch
- Task 2: minor (deferred): C+ຣ/ລ onset clusters (ຝຣັ່ງ, ບຣິສັດ, ຟຣີ, ໂປຣແກຣມ) produce bare-consonant syllables
- Task 2: minor (deferred): unbounded recursion in _is_medial_wo → RecursionError on pathological long input ("ແກວງ"*2000) — Review Focus 2 says never crash; triage at final review
- Task 2: minor (deferred): is_lao_word accepts legacy forms (ຫນ້າ, ນໍາ) — don't use it to check modern-form output
- Task 2: minor (deferred): no segment test for stray marks; report misstates ແມວກວ່າ result; ເເ→ແ fold out of scope (harmless)
- Task 2: minor (deferred): _K_FINAL_WORDS short; long-vowel ກ-final words before ວ່າ (ປາກວ່າ) still mis-split
- Task 3: minor (deferred): ຫ+cluster preference misreads rare ເຫວ → ve
- Task 3: minor (deferred): ຣ-cluster old spellings (ພຣະ, ກຣາມ), open -ອ (ກອ), loanword finals → skipped (watch skip count)
- Task 3: minor (deferred): no word-level test that ເຟສບຸກ / ໆ-words raise UnsupportedLao; fuzz not committed
- Task 3: minor (deferred): FINAL_CODES invariant uses assert (skipped under -O); error messages lack the word; double normalize
- Task 4: minor (deferred): fetch_sources builds all runs in memory for summary
- Task 4: minor (deferred): _REF_RE also matches <references>; download retries 4xx, doesn't verify SHA-256, leaves .part; untested redirect/category skipping
- Task 5: minor (deferred): main() no end-to-end test (encoding/LF guard); load_counts int() unguarded; stdout.reconfigure inside main(); relative default --out
- Task 5: minor (deferred): 2,449 skipped incl. ຣ words (ພຣະ, ຝຣັ່ງ) — romanizer gap; candidates for overrides or ຣ-cluster support
- Task 6: minor (deferred → carried into Task 7): ' in both alphabet and delimiter (luna_pinyin: delimiter only); space in delimiter; algebra may apply to abbrev dict (abbrev rule → s/k spellings); ue/oe→eu chaining noise; initial_quality ranking of y→ຫຍັງ
- Task 7: minor (deferred): shared user dict mutated by sabai2 / punctuation tests too (order-dependent); page size 9, Space, -/= not asserted; prelude fetched from master unpinned; top1_rate zip hides length mismatch; second RimeSession untested; no archive checksum; prepare_workdir docstring
- Task 8: minor (deferred): push+pull_request unfiltered (double runs); no permissions: contents: read; auth header on redirect under PS 5.1; version extraction first 10 lines
