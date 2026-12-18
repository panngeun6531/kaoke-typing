# Letter Mode and Letter Table Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **Approach A (as built).** The text below names an `affix_segmentor` and the tip ຕົວອັກສອນ.
> As built, the recognizer and the matcher tag the whole input `letters`, codes carry the
> leading backtick, and there is no affix_segmentor and no tip. Reasons (librime 1.13.1):
> with an affix_segmentor a bare `` ` `` gave an empty menu and Escape needed two presses.
> See the spec's "Approach A" note and the ledger for the evidence.

**Goal:** Typing `` ` `` plus a sound gives single Lao characters. An installed, Start Menu-linked HTML page shows the Lao consonant and vowel tables.

**Architecture:**
- One Python table, `dict-builder/src/kaoke_dict/letters.py`, generates four things:
  - a RIME letters dictionary plus its helper schema;
  - the HTML page;
  - a Markdown table block for the README.
- `lao_karaoke.schema.yaml` routes input that starts with `` ` `` to `table_translator@letters`, using a recognizer, an `affix_segmentor` and a `table_translator`. This mirrors the existing `abbrev` helper-schema pattern.
- NSIS installs the page and a shortcut in the all-users Start Menu.

**Tech Stack:** Python 3.13 + pytest, librime 1.13.1 (rime.dll via `tools/rime_session.py`), NSIS 3 (Unicode), PowerShell install-smoke on GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-17-letter-mode-design.md`

## Global Constraints

- **Branch:** work on a new branch `feat/letter-mode` cut from `main` after PR #2 is merged. Never push `main`; changes land through a PR.
- **Prefix key:** `` ` `` (grave). Recognizer pattern `"^`[a-z]*$"`. Segment tag `letters`. Tip `ຕົວອັກສອນ`.
- **Letters translator:** dictionary `lao_karaoke_letters`, `enable_completion: true`, `enable_user_dict: false`, `enable_sentence: false`.
- **Helper schema:** `lao_karaoke_letters`. It is a dependency of `lao_karaoke`, like `lao_karaoke_abbrev`, and is not in `schema_list`.
- **Word typing must not change.** `sabaidi` → ສະບາຍດີ first, and every existing test in `tools/tests/test_rime_eval.py` still passes.
- **Typed text never leaves the machine.** The page has no `<script>`, no `http:`/`https:` URL, and no web font.
- **Page file:** `KaokeTable.html` in `$INSTDIR`.
- **Shortcut:** `$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk` in the all-users context.
- **Font stack:** `"Phetsarath OT", "Noto Sans Lao", "Leelawadee UI", "Lao UI", sans-serif`.
- **Generated files are committed.** A test fails when a committed file differs from the generator's output.
- **Commit attribution:** every commit ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **`` ` `` typed by mistake** (Markdown, code). `` ` `` then Enter commits a literal `` ` ``, and `` ` `` then Esc leaves nothing composed. Tested in Task 2.
2. **Shift pressed in letter mode** commits the typed code as text (`` `kh ``), like Shift in word mode. Tested in Task 2.
3. **A digit selects in letter mode:** `` `kh2 `` commits ຄ. Tested in Task 2.
4. **Backspace past the backtick returns to word mode:** after `` `k ``, two Backspaces, then `sabaidi`, the first candidate is ສະບາຍດີ. Tested in Task 2.
5. **A PC without Phetsarath OT** still shows Lao on the page, through the Leelawadee UI fallback that ships with Windows 10/11. Tested in Task 3 (the font stack string).

---

### Task 1: The letter table and the letters dictionary

**Files:**
- Create: `dict-builder/src/kaoke_dict/letters.py`
- Create, generated: `schema/lao_karaoke_letters.dict.yaml` and `schema/lao_karaoke_letters.schema.yaml`
- Test: `dict-builder/tests/test_letters.py`

**Interfaces:**
- Consumes: `romanize.INITIALS` (dict Lao char → code); `romanize.romanize_word(word: str) -> str` (space-separated syllable codes).
- Produces:
  - `@dataclass(frozen=True) class Letter: char: str; codes: tuple[str, ...]; group: str; name: str = ""`. `group` is one of `"consonant"`, `"combined"`, `"vowel_sign"`, `"tone"`, `"sign"`, `"digit"`.
  - `LETTERS: tuple[Letter, ...]` in display order.
  - `@dataclass(frozen=True) class VowelForm: form: str; code: str; example: str`. `form` uses ◌ (U+25CC) for the consonant.
  - `VOWEL_FORMS: tuple[VowelForm, ...]`
  - `render_letters_dict(version: str) -> str`
  - `render_letters_schema() -> str`
  - `main(argv: list[str] | None = None) -> int`, with `--check`. It writes the generated files under the repo, or with `--check` returns 1 and names any committed file that differs.

**Table contents.** These exact values come from the spec. Code order within one code follows the order below.

**Consonants.**
- `codes = (INITIALS[char],)`, except ອ, which gets `("o",)`.
- Names, in order:

  ກ ໄກ່, ຂ ໄຂ່, ຄ ຄວາຍ, ງ ງົວ, ຈ ຈອກ, ສ ເສືອ, ຊ ຊ້າງ, ຍ ຍຸງ, ດ ເດັກ, ຕ ຕາ, ຖ ຖົງ, ທ ທຸງ, ນ ນົກ, ບ ແບ້, ປ ປາ, ຜ ເຜິ້ງ, ຝ ຝົນ, ພ ພູ, ຟ ໄຟ, ມ ແມວ, ຢ ຢາ, ຣ ຣົດ, ລ ລີງ, ວ ວີ, ຫ ຫ່ານ, ອ ໂອ, ຮ ເຮືອນ

**Combined consonants.**

| Char | Code |
|---|---|
| ໜ | `n` |
| ໝ | `m` |
| ຫງ | `ng` |
| ຫຍ | `ny` |
| ຫຼ | `l` |
| ຫວ | `v` |

**Vowel signs.**

| Char | Code |
|---|---|
| ະ ັ າ | `a` |
| ິ ີ | `i` |
| ຶ ື | `ue` |
| ຸ ູ | `u` |
| ົ ໍ ໂ | `o` |
| ເ | `e` |
| ແ | `ae` |
| ໄ ໃ | `ai` |
| ຳ | `am` |
| ຽ | `ia` |

**Tone marks.**

| Char | Codes |
|---|---|
| ່ | `ek`, `mai` |
| ້ | `tho`, `mai` |
| ໊ | `ti`, `mai` |
| ໋ | `jat`, `mai` |

**Signs.**

| Char | Code |
|---|---|
| ໌ | `karan` |
| ໆ | `yamok` |
| ຼ | `lo` |

**Digits.** Each digit has its name code plus `lek`.

| Digit | Codes |
|---|---|
| ໐ | `soun`, `lek` |
| ໑ | `nueng`, `lek` |
| ໒ | `song`, `lek` |
| ໓ | `sam`, `lek` |
| ໔ | `si`, `lek` |
| ໕ | `ha`, `lek` |
| ໖ | `hok`, `lek` |
| ໗ | `jet`, `lek` |
| ໘ | `paet`, `lek` |
| ໙ | `kao`, `lek` |

**VOWEL_FORMS.** There is one form per `_VOWELS` row in `romanize.py`, with the same code. Examples are your choice, but each one must already be a headword in `schema/lao_karaoke.dict.yaml`.

- [ ] **Step 1: Write the failing tests** in `dict-builder/tests/test_letters.py`:

```python
def test_consonant_codes_match_word_spelling():
    for l in LETTERS:
        if l.group == "consonant" and l.char != "ອ":
            assert l.codes == (INITIALS[l.char],), l.char
    assert len([l for l in LETTERS if l.group == "consonant"]) == 27

def test_vowel_and_tone_codes():
    by = {l.char: l.codes for l in LETTERS}
    assert by["ະ"] == ("a",) and by["ໄ"] == ("ai",) and by["ຽ"] == ("ia",)
    assert by["່"] == ("ek", "mai") and by["໙"] == ("kao", "lek")

def test_codes_are_lowercase_ascii_letters():
    assert all(re.fullmatch(r"[a-z]+", c) for l in LETTERS for c in l.codes)

def test_vowel_form_examples_are_dictionary_words_with_that_vowel():
    words = headwords("schema/lao_karaoke.dict.yaml")
    for v in VOWEL_FORMS:
        assert "◌" in v.form and v.example in words, v
        assert v.code in romanize_word(v.example).split(" ")[0], v

def test_letters_dict_lists_every_code_in_table_order():
    text = render_letters_dict("0.1.0")
    assert "name: lao_karaoke_letters" in text and "sort: original" in text
    rows = [line.split("\t") for line in text.split("...\n", 1)[1].splitlines() if "\t" in line]
    assert rows == [[l.char, c] for l in LETTERS for c in l.codes]

def test_generated_files_are_committed_and_current():
    assert letters.main(["--check"]) == 0
```

- [ ] **Step 2: Run the tests and check they fail.**
  Run `pytest dict-builder/tests/test_letters.py -v`.
  Expected: FAIL, with ModuleNotFoundError for `kaoke_dict.letters`.

- [ ] **Step 3: Implement `letters.py`.**
  - The dictionary header has `name: lao_karaoke_letters`, `version`, `sort: original` and `use_preset_vocabulary: false`. Copy the shape of `schema/lao_karaoke_abbrev.dict.yaml`.
  - The helper schema copies `schema/lao_karaoke_abbrev.schema.yaml`, with `lao_karaoke_letters` in its ids and name.
  - Fix the dictionary `version` to `"0.1.0"` so that `--check` is deterministic.
  - Run `python -m kaoke_dict.letters` to write the two schema files.

- [ ] **Step 4: Run the tests and check they pass.**
  Run `pytest dict-builder/tests -q`.
  Expected: all pass.

- [ ] **Step 5: Commit.**
  ```bash
  git add dict-builder/src/kaoke_dict/letters.py dict-builder/tests/test_letters.py schema/lao_karaoke_letters.*.yaml
  git commit -m "letters: one table for Lao consonants, vowels, tones and digits; generate the letters dictionary"
  ```

### Task 2: Letter mode in the schema

**Files:**
- Modify: `schema/lao_karaoke.schema.yaml`: dependencies, `recognizer/patterns`, segmentors, translators, and new `letters:` config.
- Modify: `installer/prepare_data.py:39-44`, `REQUIRED_SCHEMA_FILES`.
- Modify: `tools/check_installer.py:22-28`, `REQUIRED`.
- Test: `tools/tests/test_rime_eval.py`, `installer/tests/test_prepare_data.py` and `tools/tests/test_check_installer.py`.

**Interfaces:**
- Consumes: Task 1's two `schema/lao_karaoke_letters.*.yaml` files.
- Produces: in-IME letter mode, and the two files shipped in `data/`.

**Schema changes:**
- Add `lao_karaoke_letters` to `schema/dependencies`.
- Add `recognizer/patterns/letters: "^`[a-z]*$"`.
- Insert `affix_segmentor@letters` after `matcher` and before `abc_segmentor`.
- Add the translator `table_translator@letters`.
- Add a `letters:` block with:
  - `tag: letters`, `prefix: "`"`, `tips: ຕົວອັກສອນ`;
  - `dictionary: lao_karaoke_letters`;
  - `enable_completion: true`, `enable_user_dict: false`, `enable_sentence: false`.

- [ ] **Step 1: Write the failing tests** in `tools/tests/test_rime_eval.py`, in the real-librime section. Use the `rime` fixture.

```python
def test_letter_mode_consonants(rime):
    assert rime.menu("`kh")[:2] == ["ຂ", "ຄ"]
    assert rime.first("`k") == "ກ"

def test_letter_mode_vowels_tones_digits(rime):
    assert rime.menu("`a")[:3] == ["ະ", "ັ", "າ"]
    assert rime.menu("`mai")[:4] == ["່", "້", "໊", "໋"]
    assert rime.first("`ek") == "່" and rime.first("`kao") == "໙"

def test_backtick_alone_lists_letters(rime):
    assert len(rime.menu("`")) == 9          # a full first page

def test_letter_mode_digit_selects(rime):    # Review Focus 3
    assert rime.commit("`kh2") == "ຄ"

def test_backtick_enter_and_escape(rime):    # Review Focus 1
    assert rime.commit("`{Return}") == "`"
    rime.clear(); rime.simulate("`k{Escape}")
    assert not rime.is_composing() and rime.take_commit() == ""

def test_shift_in_letter_mode_commits_code(rime):  # Review Focus 2
    assert rime.commit("`kh{Shift_L}{Release+Shift_L}") == "`kh"

def test_backspace_out_of_letter_mode(rime): # Review Focus 4
    assert rime.first("`k{BackSpace}{BackSpace}sabaidi") == "ສະບາຍດີ"

def test_letters_are_not_learned(rime):
    before = rime.menu("k")
    for _ in range(3):
        rime.commit("`k1")
    assert rime.menu("k") == before
    assert not list((REPO / "rime-work" / "pytest").rglob("lao_karaoke_letters.userdb*"))
```

  Also add test rows so that:
  - `installer/tests/test_prepare_data.py` checks that both letters files are shipped;
  - `tools/tests/test_check_installer.py` checks that a listing missing `lao_karaoke_letters.dict.yaml` fails.

  Copy the shape of the existing abbrev rows.

- [ ] **Step 2: Run the tests and check they fail.**
  Run `pytest tools/tests/test_rime_eval.py -k "letter or backtick" -v`.
  Expected: FAIL. The menus are empty, or `` ` `` passes through.

- [ ] **Step 3: Implement the schema and list changes above.**
  If `rime.menu`/`first` cannot take a `{BackSpace}` sequence, use `simulate` with the session's existing key syntax.

- [ ] **Step 4: Run the tests and check they pass.**
  Run `pytest -q` from the repo root.
  Expected: all pass, including every earlier `test_rime_eval.py` test.

- [ ] **Step 5: Commit.**
  ```bash
  git commit -am "schema: backtick letter mode (table_translator@letters); ship the letters dictionary"
  ```

### Task 3: The table page and the README tables

**Files:**
- Modify: `dict-builder/src/kaoke_dict/letters.py`, adding two renderers to `main`.
- Create, generated: `installer/KaokeTable.html`
- Modify: `README.md`. Add a generated block between `<!-- letters:begin -->` and `<!-- letters:end -->`. Add a "Typing single letters" subsection under `## How to use it`, and the same in Lao under `## ພາສາລາວ`.
- Test: `dict-builder/tests/test_letters.py` and `tools/tests/test_readme.py`.

**Interfaces:**
- Consumes: `LETTERS` and `VOWEL_FORMS` from Task 1.
- Produces:
  - `render_html() -> str`
  - `render_markdown() -> str`, the Markdown tables placed between the README markers.
  - `main` now also writes or checks `installer/KaokeTable.html` and the README block.

**Page content.**
- `<html lang="lo">`, `<meta charset="utf-8">`, inline CSS only, and the Global Constraints font stack.
- The title is `ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ – Kaoke Typing`.
- Sections in this order, each with a Lao heading and a short English subtitle:
  1. ພະຍັນຊະນະ / Consonants: char, name, code.
  2. ພະຍັນຊະນະປະສົມ / Combined consonants.
  3. ສະຫຼະ / Vowels: form, code, example word with `romanize_word(example)` without spaces.
  4. ວັນນະຍຸດ ແລະ ເຄື່ອງໝາຍ / Tone marks and signs.
  5. ເລກລາວ / Lao digits.
  6. ວິທີພິມຕົວອັກສອນ / How to type single letters. It explains:
     - `` ` `` + code, then Space or 1–9 to choose;
     - `` ` `` alone shows all letters, paged with - and =;
     - `` ` `` + Enter types a `` ` ``.

**README text.**
- English, one paragraph: "Typing single letters: type `` ` `` (the key left of 1) and then the sound, for example `` `kh `` → ຂ ຄ. The full table is in Start menu → Kaoke Typing."
- Lao: the same paragraph in Lao.

- [ ] **Step 1: Write the failing tests.**

```python
def test_page_is_offline_and_complete():
    html = render_html()
    assert '<html lang="lo">' in html and 'charset="utf-8"' in html
    assert "<script" not in html.lower() and "http:" not in html and "https:" not in html
    assert '"Phetsarath OT", "Noto Sans Lao", "Leelawadee UI", "Lao UI", sans-serif' in html  # Review Focus 5
    for l in LETTERS:
        assert l.char in html and all(c in html for c in l.codes)
    for v in VOWEL_FORMS:
        assert v.form in html and v.example in html

def test_readme_block_is_generated():
    assert letters.main(["--check"]) == 0   # also covers KaokeTable.html and README block
```

  In `tools/tests/test_readme.py`, add these needles: `"<!-- letters:begin -->"`, `` "`kh" `` and `"Start menu → Kaoke Typing"`.

- [ ] **Step 2: Run the tests and check they fail.**
  Run `pytest dict-builder/tests/test_letters.py tools/tests/test_readme.py -v`.
  Expected: FAIL, with `render_html` not defined and the README needles missing.

- [ ] **Step 3: Implement the renderers.**
  - Write the README paragraphs and the markers.
  - Run `python -m kaoke_dict.letters` to write the page and the block.
  - Open `installer/KaokeTable.html` in a browser once to check it renders. Put a screenshot path or one line on it in the report.

- [ ] **Step 4: Run the tests and check they pass.**
  Run `pytest -q`.
  Expected: all pass.

- [ ] **Step 5: Commit.**
  ```bash
  git commit -am "letters: generate the Lao letter table page and the README tables"
  ```

### Task 4: Install the page and the Start Menu shortcut

**Files:**
- Modify: `installer/kaoke.nsi`. In the install section, near line 234, install the page. Add the shortcut after the files. In the uninstall section, near line 433, delete them.
- Modify: `tools/check_installer.py` `REQUIRED`: add `"kaoketable.html"`.
- Modify: `tools/ci_install_smoke.ps1`: assertions after install and after uninstall.
- Modify: `docs/testing/manual-install-test.md`: new `## 15. ตารางສະຫຼະ/ພະຍັນຊະນະ และโหมดตัวอักษร`, before `## ผลการทดสอบ`.
- Test: `installer/tests/test_kaoke_nsi.py` and `tools/tests/test_check_installer.py`.

**Interfaces:**
- Consumes: `installer/KaokeTable.html` from Task 3.
- Produces: the installed page and the shortcut.

**NSIS details.**
- `File "KaokeTable.html"` installs the page; the path is relative to the script's folder.
- The shortcut block:
  1. `SetShellVarContext all`
  2. `CreateDirectory "$SMPROGRAMS\Kaoke Typing"`
  3. `CreateShortcut "$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk" "$INSTDIR\KaokeTable.html"`
  4. `SetShellVarContext current`. The rest of the script relies on the current context.
- The uninstall block runs under `SetShellVarContext all` and restores `current` afterwards:
  - `Delete` the `.lnk`;
  - `RMDir "$SMPROGRAMS\Kaoke Typing"`;
  - `Delete /REBOOTOK "$INSTDIR\KaokeTable.html"`.

- [ ] **Step 1: Write the failing tests** in `installer/tests/test_kaoke_nsi.py`. The asserted strings come from the exact lines above.

```python
LNK = r'$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk'

def test_table_page_and_shortcut_installed():
    sec = install_section()
    assert 'File "KaokeTable.html"' in sec
    i = sec.index("SetShellVarContext all")
    assert sec.index(f'CreateShortcut "{LNK}" "$INSTDIR\\KaokeTable.html"') > i
    assert sec.index("SetShellVarContext current") > sec.index("CreateShortcut")

def test_table_page_and_shortcut_removed():
    sec = uninstall_section()
    assert f'Delete "{LNK}"' in sec and 'RMDir "$SMPROGRAMS\\Kaoke Typing"' in sec
    assert 'Delete /REBOOTOK "$INSTDIR\\KaokeTable.html"' in sec
    assert sec.index("SetShellVarContext all") < sec.index(f'Delete "{LNK}"') < sec.index("SetShellVarContext current")
```

  Use the file's existing section helpers if they exist; otherwise split on `Section "Kaoke Typing"` and `Section "Uninstall"`. Add a `check_installer` test that a listing without `KaokeTable.html` fails.

- [ ] **Step 2: Run the tests and check they fail.**
  Run `pytest installer/tests/test_kaoke_nsi.py tools/tests/test_check_installer.py -v`.
  Expected: FAIL.

- [ ] **Step 3: Implement the NSIS changes and the `REQUIRED` entry.**
  - In `ci_install_smoke.ps1`, after install, use `Assert-That` to check:
    - `Test-Path "$InstallDir\KaokeTable.html"`;
    - the `.lnk` exists under `"$env:ProgramData\Microsoft\Windows\Start Menu\Programs\Kaoke Typing"`.
  - After uninstall, assert both are gone. Use the script's existing install-dir variable.
  - Write manual test §15:
    1. The Start Menu entry opens the page, and the Lao text renders.
    2. In Notepad, `` `kh `` gives ຂ ຄ, and `2` types ຄ.
    3. `` ` `` alone shows letters, paged with -/=.
    4. `` ` `` + Enter types `` ` ``.
    5. `sabaidi` is unchanged.
    6. After uninstall, the Start Menu entry is gone.

- [ ] **Step 4: Run the tests and check they pass.**
  Run `pytest -q`, `python tools/check_identity.py` and `python tools/check_winsparkle.py`.
  Expected: all pass, and both checks exit 0.

- [ ] **Step 5: Commit and push, then verify CI.**
  ```bash
  git commit -am "installer: table page and Start menu shortcut; install-smoke and manual test 15"
  git push -u origin feat/letter-mode
  ```
  Run `gh run watch` on the `build-installer` run.
  Expected: build and both install-smoke jobs succeed, and the new assertions are PASS in the smoke log.
