# Letter mode and the letter table: design

Date: 2026-12-17. Status: approved by the owner 2026-12-17; as built in Plan 3.

> **Approach A (as built).** The design below names `affix_segmentor@letters` and the tip
> ຕົວອັກສອນ. Plan 3 shipped without them. The `recognizer` pattern `^`[a-z]*$` and the
> `letters` tag on the matcher cover the whole input, so every code carries its leading
> backtick (`` `k ``, `` `kh ``) and the letters translator is a plain `table_translator`
> with `tag: letters`. Reasons, both measured in librime 1.13.1: with an `affix_segmentor`
> the bare `` ` `` showed an empty menu, and Escape needed two presses to clear it. With
> no affix_segmentor there is no tip. Two later additions: a second recognizer pattern
> `^``$` that no translator serves, so `` `` `` and ```` ``` ```` stay literal, and one extra
> dictionary line per letter for the bare `` ` ``, so it lists the table in Lao order.

## Intent

Users need two things:

- **A table** of Lao consonants (ພະຍັນຊະນະ) and vowels (ສະຫຼະ) that shows what to type for each one. They use it to learn how karaoke spelling maps to Lao.
- **A way to type one letter at a time.** Today the IME only offers whole words, so a lone ກ, a vowel sign such as ະ, or a tone mark cannot be typed.

## Goals

- **Letter mode.** Typing `` ` `` (backtick) followed by a sound gives single Lao characters as candidates. For example, `` `kh `` gives ຂ and ຄ. Typing `` ` `` alone lists every character, paged with `-` and `=`.
- **Table page.** An HTML page is installed with the program, with a Start Menu shortcut. It lists:
  - consonants, combined consonants, vowel forms, tone marks and signs, and Lao digits;
  - the code to type for each;
  - how letter mode works.

  The usage guide and the README carry the same tables.
- **One source.** The letter dictionary and the HTML page are generated from one Python table. That table reuses `romanize.INITIALS` for consonant sounds, so the table, letter mode and word spelling cannot drift apart.

## Non-goals

- No item in the language-bar right-click menu. That would need a change to the Weasel fork.
- No typing of a whole compound vowel around a consonant (such as ເ◌ືອ) as one candidate. Letter mode inserts one character at a time; the page shows the full forms.
- No change to word candidates or their ranking.

## Anti-goals

- Normal typing (`sabaidi`) must behave exactly as before.
- Letters chosen in letter mode must not be learned into the user dictionary.
- The page must not load anything from the network (no web fonts, no scripts).

## Approaches considered

| Area | Option | Outcome |
|---|---|---|
| Letter typing | **A. Backtick prefix mode** | **Chosen by the owner.** Normal word candidates stay untouched, and `` ` `` alone doubles as an in-IME table. |
| Letter typing | B. Mix letters into word candidates | Rejected: it clutters the list and the letters sink to later pages. |
| Letter typing | C. A toggle key for letter mode | Rejected: users would switch back and forth, and it needs fork changes. |
| Table | **A. Generated HTML page plus a Start Menu shortcut** | **Chosen by the owner.** |
| Table | B. Option A plus a language-bar menu item | Rejected for now: it needs a fork change. |

## Design

- **Letter mode in RIME** follows the same pattern as the existing `abbrev` table.
  - `lao_karaoke.schema.yaml` gets:
    - recognizer pattern `letters: "^`[a-z]*$"`;
    - `affix_segmentor@letters` with prefix `` ` `` and tip `ຕົວອັກສອນ`;
    - `table_translator@letters`.
  - The translator's settings are:
    - dictionary `lao_karaoke_letters`;
    - `enable_completion: true`, so `` ` `` alone and partial codes list everything that matches;
    - `enable_user_dict: false`;
    - `enable_sentence: false`.
  - The dictionary is compiled through a helper schema `lao_karaoke_letters`, listed as a dependency like `lao_karaoke_abbrev`.
  - If the user wants a literal `` ` ``, they type `` ` `` and press Enter.
- **Contents and codes.** Each entry can have more than one code; the order within a code is the Lao alphabet order. Owner may correct any code.
  - **Consonants (27):** the code comes from `INITIALS`, for example ກ `k`, ຂ/ຄ `kh`, ສ/ຊ `s`. ອ gets `o`.
  - **Combined consonants:** ໜ `n`, ໝ `m`, ຫງ `ng`, ຫຍ `ny`, ຫຼ `l`, ຫວ `v`.
  - **Vowel signs, one character each:**

    | Sign | Code |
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

  - **Tone marks:** ່ `ek`, ້ `tho`, ໊ `ti`, ໋ `jat`. All four are also under `mai`.
  - **Other signs:** ໌ `karan`, ໆ `yamok`, subscript ຼ `lo`.
  - **Digits:** ໐–໙ by their names, from `soun` to `kao`. All ten are also under `lek`.
- **Generator.** A new `dict-builder/src/kaoke_dict/letters.py` holds the table, including the consonant names (ກ ໄກ່, ຂ ໄຂ່ …) and example words for the vowel forms. It writes:
  - `schema/lao_karaoke_letters.dict.yaml`;
  - the helper schema;
  - `installer/KaokeTable.html`.

  A test fails if the committed files differ from the generated ones.
- **Page.** One static, self-contained HTML file, in Lao with short English subtitles.
  - Fonts: "Phetsarath OT", "Noto Sans Lao", "Lao UI", sans-serif.
  - Sections: consonants with name and code; combined consonants; vowel forms shown on ◌ with code and an example word; tone marks and signs; digits; and how to use letter mode.
  - It has no scripts and no external links.
- **Installer.**
  - `KaokeTable.html` goes into `$INSTDIR`.
  - The shortcut is `$SMPROGRAMS\Kaoke Typing\Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ.lnk`, in the all-users Start Menu, because the install is per-machine.
  - Uninstall removes the shortcut, its folder and the page.
  - `prepare_data.py` and `check_installer.py` learn the new files.
- **Tests.**
  - RIME evaluation:
    - `` `kh `` gives ຂ, ຄ;
    - `` ` `` alone gives candidates;
    - `` `ek `` gives ່;
    - `sabaidi` gives the same candidates as before;
    - letters are not written to the user dictionary;
    - `` ` `` + Enter commits `` ` ``.
  - Generator sync test.
  - Installer static checks for the shortcut and for its removal.
  - Install-smoke checks that the page and the shortcut exist, and that uninstall removes them.
  - A new manual test step.

## Constraints

- Typed text never leaves the machine.
- The page makes no network requests.
- Work happens on a new branch from `main`, after PR #2 is tested and merged.

## Left to the builder

- Page layout details and CSS.
- The exact example words, taken from the existing dictionary.
- How the generator is invoked, following the existing `build_dict` CLI.

## Calls made without the owner (please check)

1. **Spelling.** The shortcut uses the standard spelling ພະຍັນຊະນະ, not ພະຍັນສະນະ.
2. **Codes.** The tone-mark and digit codes are the Lao names (ek / tho / ti / jat, soun … kao). Other spellings can be added as extra codes.
3. **Native review.** The consonant names and the Lao page text need a native speaker's review, the same as the README.
