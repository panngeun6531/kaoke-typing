# Settings Window Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The tray's **Settings (S)** opens a "Kaoke Typing – ຕັ້ງຄ່າ" window. In it the user:
- picks the select key (Space / Enter / both);
- manages personal shortcuts in a ຄຳຫຍໍ້ / ຄຳເຕັມ table, with a short-word suggestion taken from the dictionary;
- opens the letter table page.

Saving deploys, and rolls back if the deploy fails.

**Architecture:**
- **Pure core, separate from the window.** The logic lives in `weasel/WeaselDeployer/kaoke/`. It uses only standard C++ and Win32 file calls: no WTL, no `rime_api.h`, no `stdafx.h`. It is unit-tested by a console exe `TestKaokeSettings.exe`, built and run by a fast CI job, because the dev machine has no C++ toolchain.
- **Callers of the core:** `KaokeDeployer.exe` uses it from:
  - three command-line actions, for CI and install-smoke;
  - a WTL dialog, for people.
- **Behaviour of each select-key mode** is proved in real librime through the Python harness. The proof uses golden patch files that the C++ writer must reproduce byte-for-byte.

**Tech Stack:**
- C++17 with WTL in the Weasel 0.17.4 fork (MSBuild, VS2022);
- librime 1.13.1, including librime-lua and Lua 5.4;
- Python 3.13 with pytest (`tools/rime_session.py`);
- NSIS 3;
- PowerShell install-smoke on GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-18-kaoke-settings-design.md`. Its "Security and risk review" table (R1–R12) is binding.

## Global Constraints

- **Branches:**
  - Main repo: `feat/kaoke-settings`, which already exists and holds the spec commit.
  - Fork: create `feat/kaoke-settings` in `weasel/` from `kaoke` (b4638d8) and push it to the fork's `origin`. The main repo's submodule pointer follows it.
  - Never push `main` or the fork's `kaoke`. Fast-forwarding `kaoke` happens at merge time, with the owner's OK.
- **Network:** github.com drops connections often. Wrap every push, fetch and `gh` call in a retry loop of up to 8 attempts.
- **Python:** run it as `.venv/Scripts/python`. Scripts that print Lao call `sys.stdout.reconfigure(encoding="utf-8")`.
- **User files** live in the folder from `WeaselUserDataPath()` (default `%AppData%\KaokeTyping`):
  - `lao_karaoke.custom.yaml`
  - `lao_karaoke_custom_phrase.txt`
- **Shared data** is read from `WeaselSharedDataPath()` (`<install>\data`):
  - `lao_karaoke.dict.yaml`
  - `lao_karaoke_abbrev.dict.yaml`
- **Table page:** `WeaselSharedDataPath().parent_path() / L"KaokeTable.html"`.
- **Marker:** every line the window manages ends with exactly `  # kaoke-settings` (two spaces, `#`, one space, `kaoke-settings`).
- **Validation (R3):**
  - Short word: `^[a-z]{1,32}$`.
  - Full word: 1–100 UTF-16 units, with no character below U+0020 and none of U+007F–U+009F, U+2028 or U+2029.
- **Default unchanged:** with no `lao_karaoke.custom.yaml`, typing behaves exactly as today, and the shipped `schema/lao_karaoke.schema.yaml` is not edited.
- **Privacy (R11):** no shortcut text in any log, and no network.
- **Exit codes of `KaokeDeployer.exe /kaoke-*`:**

  | Code | Meaning |
  | --- | --- |
  | 0 | Done. |
  | 1 | Write, deploy or I/O failure, or another deployer is running. |
  | 2 | Handed off; this is the existing code. |
  | 3 | Refused: the user's file is not understood (R2). The file is unchanged. |
  | 4 | Bad arguments or invalid input. |
- **UI labels** are pinned verbatim in Task 6.
- **Commit attribution:** every commit, in both repos, ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **A hand-written `lao_karaoke.custom.yaml`** with comments, other keys and its own key_binder entries. A save keeps every byte of it apart from the window's own marked lines. Tested in Task 4, `test_yaml_preserves_user_content`, and in install-smoke in Task 5.
2. **A deploy that fails after a save** leaves the user able to type. The files are restored and redeployed. Tested in Task 5, `test_save_restores_on_deploy_failure`.
3. **Typing Lao into the window's own Full word box, then pressing Save at once,** does not hang KaokeServer. Covered by manual test §16 step 7 (Task 6); a unit test cannot reach it.
4. **A full word mixing known and unknown parts** (`ສະບາຍດີ!`, Latin letters, Lao digits) gives no suggestion, never a wrong one. Tested in Task 2, `test_suggest_unknown_part_gives_nothing`.
5. **A phrase file with CRLF endings, a BOM, comments, and a last line without a newline.** Adding, editing and deleting change only the lines involved. Tested in Task 3, `test_phrase_file_round_trip_and_minimal_edits`.

---

### Task 1: Select-key modes proved in librime

**Files:**
- Create: `tests/settings/select_key_enter.custom.yaml`
- Create: `tests/settings/select_key_both.custom.yaml`
- Create: `schema/lua/kaoke_space.lua`
- Create: `tools/rime_keys.py`
- Modify: `tools/rime_eval.py`. `prepare_workdir` also copies `schema/lua/*.lua` into `work/lua/`.
- Modify: `installer/prepare_data.py`. Copy `schema/lua/*.lua` to `<out>/lua/`, and require `lua/kaoke_space.lua`.
- Modify: `tools/check_installer.py`. Add `kaoke_space.lua` to `REQUIRED`.
- Test: `tools/tests/test_select_key.py`, plus the existing `installer/tests` and `tools/tests/test_check_installer.py`.

**Interfaces:**
- Produces:
  - **Two golden files.** Each is the exact full text `KaokeDeployer` writes into an empty user folder for that mode. They are UTF-8 without BOM, with LF line endings and a final newline. Space mode writes an empty file. Task 4 reproduces them byte-for-byte.
  - **`tools/rime_keys.py`.** It is called as `python -I tools/rime_keys.py --rime-dir DIR --work DIR [--custom FILE] SEQ...`. It prepares `work`, copies FILE to `work/lao_karaoke.custom.yaml`, opens one `RimeSession`, and for each SEQ prints one JSON line `{"keys": SEQ, "commit": str, "handled": bool, "menu": [str, ...]}`. `handled` is the result of the last key, and `menu` holds the candidates on screen after the sequence. The composition is cleared between sequences.
- Golden content, Enter mode (2-space indentation):

  ```yaml
  patch:
    "engine/processors/@before 1": lua_processor@*kaoke_space  # kaoke-settings
    "key_binder/bindings/+":
      - { when: has_menu, accept: Return, send: Shift+space }  # kaoke-settings
  ```

  Both mode: the same, but without the `engine/processors` line and with `send: space`. (As built, per ruling T1-a.)

- [ ] **Step 1: Write the failing tests.** Each mode runs `tools/rime_keys.py` in a subprocess, because librime allows one engine per process and the session fixture holds one. Skip the module when `librime/dist/lib/rime.dll` is missing, as `conftest.py` does.

```python
# Enter mode (golden select_key_enter.custom.yaml)
assert commit("sabaidi{Return}") == "ສະບາຍດີ"
assert commit("sabaidi{space}") == "sabaidi "
assert commit("sabaidi{Shift_L}{Release+Shift_L}") == "sabaidi"
assert commit("`kh{Return}") == "ຂ"
assert commit("``{Return}") == "``"
assert commit("sabaidi2")  # a digit still selects: equals menu("sabaidi")[1]
assert handled("{space}") is False          # not composing: Space goes to the app
assert menu_page2_differs("sab", "{equal}")  # schema's -/= paging bindings survive the /+ append
# Both mode (golden select_key_both.custom.yaml)
assert commit("sabaidi{Return}") == "ສະບາຍດີ"
assert commit("sabaidi{space}") == "ສະບາຍດີ"
# Space mode (no custom file): today's behaviour
assert commit("sabaidi{space}") == "ສະບາຍດີ"
assert commit("sabai{Return}") == "sabai"
assert "lua_processor" not in (work / "build" / "lao_karaoke.schema.yaml").read_text("utf-8")
# Goldens: every non-blank line except "patch:" and the "key_binder/bindings/+" key line ends with "  # kaoke-settings"
```

- [ ] **Step 2: Run the tests and see them fail.** Command: `.venv/Scripts/python -m pytest tools/tests/test_select_key.py -q`. Expected: the tests fail because the goldens, the Lua file and `rime_keys.py` do not exist yet.

- [ ] **Step 3: Implement.**
  - **Order of tries for "Space commits Latin plus a space" (spec answer 2):**
    1. First try a pure key_binder binding in the golden.
    2. If none makes `commit("sabaidi{space}") == "sabaidi "` pass, use the Lua processor below.
    3. If `@before 1` is not accepted by librime 1.13.1, record which form worked in the report.
  - **`schema/lua/kaoke_space.lua`:** about 15 lines, with no `io`, `os`, `require` or network (R5). It returns a processor function:
    - It handles only a Space press with no modifiers, not a release, while `env.engine.context:is_composing()`.
    - In that case it runs `env.engine:commit_text(ctx.input .. " ")` and `ctx:clear()`, then returns 1 (kAccepted).
    - Otherwise it returns 2 (kNoop).
  - **The goldens** are the final passing patch text.

- [ ] **Step 4: Run all the Python tests and see them pass.** Command: `PYTHONPATH=dict-builder/src .venv/Scripts/python -m pytest dict-builder/tests tools/tests installer/tests -q`. Expected: everything passes, including the existing `test_rime_eval.py`.

- [ ] **Step 5: Commit** with the message `settings: select-key patches proved in librime (Space/Enter/both), Lua space processor`.

---

### Task 2: C++ core test harness, CI job, and the short-word suggestion

**Files (fork `weasel/`, branch `feat/kaoke-settings`):**
- Create: `WeaselDeployer/kaoke/KaokeSuggest.h` and `KaokeSuggest.cpp`
- Create: `test/TestKaokeSettings/TestKaokeSettings.vcxproj`. Model it on `test/TestResponseParser`, but it uses no Boost and no precompiled header, builds x64 Release only, and uses `OutDir $(SolutionDir)msbuild\$(Configuration)\$(Platform)\`.
- Create: `test/TestKaokeSettings/main.cpp`. Each test is a `static void test_xxx()`. A `CHECK(cond)` macro prints `FAIL file:line expr` and counts failures. The exe exits 1 if any check failed.
- Create: `test/TestKaokeSettings/testdata/mini.dict.yaml`. A tiny dictionary that contains a header up to `...`, a `#` comment line, ຮັກ with `hak` 353 and `huk` 88, ຂ້ອຍ `khoi`, ເຈົ້າ `jao`, ສະບາຍດີ `sa bai di`, ສະບາຍ `sa bai`, ດີ `di`, ຫຼາຍ `lai`, ໄປ with `pai` 10 and `bai` 5, and one row without a weight.

**Files (main repo):**
- Modify: `.github/workflows/ci.yml`.
  - Add a job `cpp-unit` on `windows-2022`. It checks out with `submodules: true` and `persist-credentials: false`, then runs `microsoft/setup-msbuild` pinned to the same SHA as in `build-installer.yml`.
  - It builds with `msbuild weasel\test\TestKaokeSettings\TestKaokeSettings.vcxproj /p:Configuration=Release /p:Platform=x64 /p:SolutionDir=$PWD\weasel\`.
  - It runs `weasel\msbuild\Release\x64\TestKaokeSettings.exe "$PWD"`. A non-zero exit fails the job.
  - Add `feat/kaoke-settings` to the `push.branches` of `ci.yml` and `build-installer.yml`. This follows the `feat/plan2` precedent; Task 6 removes it again.
- Modify: the submodule pointer `weasel`.

**Interfaces (namespace `kaoke::settings`, header `kaoke/KaokeSuggest.h`):**
- Produces:

  ```cpp
  struct Reading { std::wstring code; long long weight; };   // code as in the dict: L"sa bai di"
  class Dictionary {
   public:
    static Dictionary FromUtf8(std::string_view text);   // rows after the "..." line; '#' lines skipped; word\tcode[\tweight] (no weight = 0)
    static std::optional<Dictionary> Load(const std::filesystem::path& path);  // nullopt if unreadable
    const std::vector<Reading>* Find(std::wstring_view word) const;  // weight desc, file order on ties; nullptr if absent
    bool HasJoinedCode(std::wstring_view code) const;  // code with spaces removed equals `code` (L"sabaidi", L"sbd")
    size_t MaxWordLength() const;
  };
  std::vector<std::wstring> SuggestShortWords(const Dictionary& dict, std::wstring_view full_word, size_t max = 5);
  ```

- `TestKaokeSettings.exe <repo-root>` reads `<repo-root>\schema\lao_karaoke.dict.yaml`, `<repo-root>\tests\settings\*` and its own `testdata` (resolved next to `main.cpp` via `__FILE__`, or passed in).

- [ ] **Step 1: Write the failing tests in `main.cpp`.**

```cpp
test_suggest_basic:          Suggest(mini, L"ຂ້ອຍຮັກເຈົ້າ")[0] == L"khj"
test_suggest_longest_match:  Suggest(mini, L"ສະບາຍດີຫຼາຍ")[0] == L"sbdl"     // ສະບາຍດີ beats ສະບາຍ+ດີ
test_suggest_single_word:    Suggest(mini, L"ສະບາຍດີ")[0] == L"sbd"
test_suggest_alternates:     Suggest(mini, L"ຂ້ອຍຮັກເຈົ້າ") == {L"khj"}  // hak and huk both start with h: deduplicated
                             Suggest(mini, L"ຂ້ອຍໄປ") == {L"kp", L"kb"}    // ໄປ: pai 10, bai 5 (test-only readings)
test_suggest_unknown_part_gives_nothing: empty for L"ສະບາຍດີ!", L"ສະບາຍດີabc", L"໑໒", L"" 
test_suggest_spaces_skipped: Suggest(mini, L"ສະບາຍດີ ຫຼາຍ")[0] == L"sbdl"
test_suggest_cap:            result size <= max, primary first, no duplicates
test_dict_weight_order:      Find(L"ຮັກ")->at(0).code == L"hak"; row without weight has weight 0
test_dict_has_joined_code:   HasJoinedCode(L"sabaidi") && !HasJoinedCode(L"sbdx")
test_real_dictionary:        with <repo-root>\schema\lao_karaoke.dict.yaml: khj for ຂ້ອຍຮັກເຈົ້າ, sbdl for ສະບາຍດີຫຼາຍ
```

- [ ] **Step 2: Push both repos and see `cpp-unit` fail.**
  - Commit in the fork, push its `feat/kaoke-settings`, bump the submodule in the main repo, and push.
  - Watch with `gh run watch` on the `CI` run.
  - Expected: `cpp-unit` fails at compile time or with FAIL lines.

- [ ] **Step 3: Implement `KaokeSuggest.cpp`.**
  - Decode UTF-8 with `MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, …)`.
  - Split the full word greedily: at each position, try lengths from `min(MaxWordLength(), remaining)` down to 1 and take the first word found. Skip U+0020 and U+200B. If a position matches nothing, return `{}`.
  - For each part, build its list of distinct initials strings in reading order. Each string is the first character of each syllable code. A syllable that does not start with `a–z` makes that reading unusable.
  - The primary suggestion takes the first entry of every part. Then, for each part from left to right and each of its alternative entries, add the primary with only that part swapped. Remove duplicates and cap the list at `max`.

- [ ] **Step 4: Push and see `cpp-unit` pass.** The build job (`build-installer.yml`) must stay green as well.

- [ ] **Step 5: Commit messages.**
  - Fork: `kaoke: settings core: short-word suggestion from the dictionary (+ unit tests)`.
  - Main repo: `ci: cpp-unit job for the settings core; bump weasel`.

---

### Task 3: Phrase file model and input validation

**Files (fork):**
- Create: `WeaselDeployer/kaoke/KaokePhraseFile.h` and `KaokePhraseFile.cpp`
- Test: `test/TestKaokeSettings/main.cpp`, with new tests.

**Interfaces:**
- Produces:

  ```cpp
  enum class InputError { kNone, kEmpty, kNotAz, kTooLong, kControlChar };
  InputError ValidateShortWord(std::wstring_view code);  // ^[a-z]{1,32}$
  InputError ValidateFullWord(std::wstring_view word);   // Global Constraints
  struct PhraseEntry { size_t line; std::wstring word; std::wstring code; };
  class PhraseFile {
   public:
    static std::optional<PhraseFile> Parse(std::string_view bytes);  // nullopt on invalid UTF-8 (R2)
    std::vector<PhraseEntry> Entries() const;  // rows "word\tcode[\tweight]" with a valid word and a valid code, file order
    void Add(std::wstring_view word, std::wstring_view code);               // appends "word\tcode"
    void Update(size_t line, std::wstring_view word, std::wstring_view code); // keeps that line's weight field
    void Remove(size_t line);
    std::vector<std::wstring> DuplicateCodes(std::wstring_view code, std::optional<size_t> except_line) const; // full words already using `code`
    std::string Serialize() const;
  };
  ```

- **Rules:**
  - A BOM is kept.
  - Each line keeps its own terminator.
  - New lines use CRLF if the first terminator in the file is CRLF, otherwise LF.
  - Before appending, a last line without a terminator gets one.
  - Lines that are not entries (comments, blank lines, other codes such as `sa bai`) are never changed and never shown.

- [ ] **Step 1: Write the failing tests.**

```cpp
test_validate_short: kNone for L"khj", L"a", 32×'a'; kTooLong for 33×'a'; kNotAz for L"KHJ", L"kh j", L"k`", L"ກ"; kEmpty for L""
test_validate_full:  kNone for L"ຂ້ອຍຮັກເຈົ້າ", L"ສະບາຍດີ ຫຼາຍ"; kControlChar for L"a\tb", L"a\nb", L"a\rb", L"a\x85", L"a\u2028"; kTooLong at 101 units; kEmpty for L""
test_phrase_file_round_trip_and_minimal_edits:
  input = BOM + "# mine\r\nສະບາຍດີຫຼາຍ\tsbdl\t9\r\nweird line\r\nຂ້ອຍ\tKHOI\r\nຮັກ\th"   (no final newline)
  Serialize() of the unchanged parse == input
  Entries() == [{line 1, ສະບາຍດີຫຼາຍ, sbdl}, {line 4, ຮັກ, h}]           // KHOI is not a valid code: hidden, kept
  Add(ຂ້ອຍຮັກເຈົ້າ, khj) -> input + "\r\n" + "ຂ້ອຍຮັກເຈົ້າ\tkhj\r\n"
  Update(1, ສະບາຍດີຫຼາຍໆ, sbdl) keeps "\t9"; every other line byte-identical
  Remove(4) removes only that line
test_phrase_invalid_utf8: Parse("\xff\xfe\x00") == nullopt
test_phrase_duplicates: DuplicateCodes(L"sbdl", nullopt) == {L"ສະບາຍດີຫຼາຍ"}; with except_line 1 -> empty
test_phrase_empty_file: Parse("") ok, Add writes "word\tcode\n"
```

- [ ] **Step 2: Push and see `cpp-unit` fail on the new tests.**
- [ ] **Step 3: Implement `KaokePhraseFile.cpp`.** Store the lines as raw byte strings, each with its terminator, and decode only what `Entries()` needs.
- [ ] **Step 4: Push and see `cpp-unit` pass.**
- [ ] **Step 5: Commit.**
  - Fork: `kaoke: settings core: custom phrase file model and input validation`.
  - Main repo: the submodule bump.

---

### Task 4: Select-key patch editor for `lao_karaoke.custom.yaml`

**Files (fork):**
- Create: `WeaselDeployer/kaoke/KaokeSelectKey.h` and `KaokeSelectKey.cpp`
- Test: `test/TestKaokeSettings/main.cpp`. It reads the goldens from `<repo-root>\tests\settings\`.

**Interfaces:**
- Produces:

  ```cpp
  enum class SelectKey { kSpace, kEnter, kBoth };
  struct YamlEdit { bool refused; std::string text; std::wstring reason; };  // reason: short English, shown in the window
  YamlEdit ApplySelectKey(std::string_view current, SelectKey mode);
  std::optional<SelectKey> ReadSelectKey(std::string_view current);  // nullopt = refused; no managed lines = kSpace
  ```

- **Managed lines:**
  - The managed lines are exactly the marked lines of the Task 1 goldens. Embed them as constants.
  - **Removing:** drop every line that ends with the marker.
  - **Inserting:**
    - The managed `engine/processors` line goes directly after `patch:`.
    - The managed entry goes at the end of the `"key_binder/bindings/+"` block, after any entries the user wrote there.
    - If that block does not exist, create it.
    - If `patch:` does not exist, append it.
  - **Indentation:**
    - Child keys use the indentation of `patch:`'s first child, or 2 spaces if it has none.
    - List items use the key's indentation plus 2.
  - **Space mode:** after removing the managed lines:
    - delete the `"key_binder/bindings/+"` line if the block has no entries left;
    - delete `patch:` if it has no children left;
    - leave a file of only comments as it is.
  - **Formatting:** the BOM and the line terminators are kept exactly as they are; new lines follow the file's first terminator.
  - **Key spelling:** the key may be written with `"`, with `'`, or unquoted.
- **Refuse (R2), leaving the text unchanged and giving a reason, when the file has any of these:**
  - invalid UTF-8;
  - a tab in the indentation;
  - more than one top-level `patch:`;
  - `patch:` followed by a value on the same line, as in flow style (`patch: {…}`);
  - a `"key_binder/bindings/+"` value written on the same line (`[…]`);
  - an `"engine/processors/@before 1"` line without the marker;
  - a document marker `---` after the first content line.

- [ ] **Step 1: Write the failing tests.**

```cpp
test_yaml_goldens: ApplySelectKey("", kEnter).text == file(tests/settings/select_key_enter.custom.yaml); same for kBoth; ApplySelectKey("", kSpace).text == ""
test_yaml_preserves_user_content:
  user = "# my note\npatch:\n  \"menu/page_size\": 7\n  \"key_binder/bindings/+\":\n    - { when: always, accept: Control+j, send: Down }\ncustomization:\n  distribution_code_name: x\n"
  e = ApplySelectKey(user, kEnter): every line of `user` is in e.text in the same order; user's Control+j entry comes before the managed entry
  ApplySelectKey(e.text, kSpace).text == user                                         // byte-identical round trip
  ApplySelectKey(e.text, kBoth) has no engine/processors line and still the Return entry
test_yaml_idempotent: Apply(Apply(x, m).text, m).text == Apply(x, m).text for each mode and x in {"", user}
test_yaml_crlf_bom: BOM + CRLF input -> output keeps BOM; every terminator CRLF
test_yaml_indent_4: "patch:\n    \"menu/page_size\": 7\n" -> managed key lines indented 4, list item 6
test_yaml_refuses: each refusal case above -> refused == true, text == input, reason non-empty
test_yaml_read_mode: ReadSelectKey of each golden == its mode; of "" == kSpace; of a refused file == nullopt
```

- [ ] **Step 2: Push and see `cpp-unit` fail.**
- [ ] **Step 3: Implement it as a line-based editor.** Do not use a YAML library: the job is to keep every byte the window does not own.
- [ ] **Step 4: Push and see `cpp-unit` pass.**
- [ ] **Step 5: Commit.**
  - Fork: `kaoke: settings core: select-key patch editor that keeps the user's file`.
  - Main repo: the submodule bump.

---

### Task 5: Save with rollback, and the `/kaoke-*` command-line actions

**Files (fork):**
- Create: `WeaselDeployer/kaoke/KaokeSave.h` and `KaokeSave.cpp`
- Create: `WeaselDeployer/KaokeCli.h` and `KaokeCli.cpp`
- Modify: `WeaselDeployer/WeaselDeployer.cpp`. `Run()` dispatches `/kaoke-*` to `RunKaokeCli` before the other options.
- Modify: `WeaselDeployer/Configurator.h` and `Configurator.cpp`. Add `bool Configurator::DeployAndVerify()`.
- Modify: `WeaselDeployer/WeaselDeployer.vcxproj` and `.filters`. Add the new `.cpp` files, with the `kaoke\*.cpp` files set to `PrecompiledHeader NotUsing`.
- Modify: `WeaselDeployer/xmake.lua`. Add `add_files("./kaoke/*.cpp")`.
- Test: `test/TestKaokeSettings/main.cpp` (KaokeSave only).

**Files (main repo):**
- Modify: `tools/ci_install_smoke.ps1`. Add a function `Test-SettingsActions`, called in the admin round after the first install is verified and before the upgrade.
- Modify: the submodule pointer.

**Interfaces:**
- Consumes:
  - Task 2: `Dictionary`, `SuggestShortWords`.
  - Task 3: `PhraseFile`, `Validate*`.
  - Task 4: `ApplySelectKey`.
- Produces:

  ```cpp
  struct FileChange { std::filesystem::path path; std::string bytes; };
  enum class SaveOutcome { kSaved, kWriteFailed, kDeployFailedRestored, kRestoreFailed };
  SaveOutcome SaveAndDeploy(const std::vector<FileChange>& changes, const std::function<bool()>& deploy);
  // KaokeCli.h
  bool IsKaokeCli(LPCWSTR cmdline);
  int RunKaokeCli(Configurator& configurator);   // parses CommandLineToArgvW(GetCommandLineW()); returns the Global Constraints exit codes
  ```

- **`SaveAndDeploy` (R1):**
  - A change whose bytes equal the file's current bytes is skipped.
  - For each change, copy the existing file to `<path>.bak`, overwriting any old one, or remember that the file was absent.
  - Write `<path>.tmp`, then `MoveFileExW(tmp, path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)`.
  - If a write fails, undo the writes already done and return `kWriteFailed` without deploying.
  - If `deploy()` returns false, restore every file the same way (deleting any that were absent before) and call `deploy()` again. Return `kDeployFailedRestored`, or `kRestoreFailed` if the restore or the second deploy fails.
  - If nothing changed, `deploy` is not called and the result is `kSaved`.
- **`DeployAndVerify()`:**
  - It works like `UpdateWorkspace` (the same mutex and the same maintenance calls).
  - It returns true only if `rime->deploy()` returned True and `schema_open("lao_karaoke")` gives `schema/schema_id == "lao_karaoke"`.
  - It shows no message boxes.
- **CLI actions:**

  | Action | What it does |
  | --- | --- |
  | `/kaoke-suggest <full-word> <out-file>` | Writes the suggestions to the out-file as UTF-8 without BOM, one per line (empty if there are none), and exits 0. It does not deploy. |
  | `/kaoke-select-key space\|enter\|both` | Runs `ApplySelectKey`, exits 3 if refused, then runs `SaveAndDeploy`. |
  | `/kaoke-add-phrase <code> <full-word>` | Validates both, exits 4 if invalid, runs `PhraseFile::Add`, then `SaveAndDeploy`. It exits 3 if the phrase file is not valid UTF-8. |

  `SaveAndDeploy` maps to exit codes as follows: `kSaved` gives 0, every other outcome gives 1.

  The CLI actions keep the existing elevation hand-off and the exclusive mutex. They print nothing, show no window, and never put the phrase text into a log.

- [ ] **Step 1: Write the failing tests.**
  - **Unit tests.** Use a temp dir and a fake deploy:

```cpp
test_save_writes_atomically: new bytes on disk, <path>.bak == old bytes, no <path>.tmp left
test_save_restores_on_deploy_failure: deploy = [n]{ return ++n > 1; } -> kDeployFailedRestored, files == old bytes, deploy called twice
test_save_absent_file_removed_on_failure: file absent before, deploy fails -> file absent again
test_save_skips_unchanged: same bytes -> deploy not called, kSaved
```

  - **Install-smoke** (`Test-SettingsActions`), using `Invoke-Program` on `$InstallDir\KaokeDeployer.exe` with the user folder `%APPDATA%\KaokeTyping`. First move the user's own two files aside, if they exist, and put them back in a `finally`. Then:
    1. `/kaoke-suggest ຂ້ອຍຮັກເຈົ້າ <tmp>` exits 0, and its first line is `khj`. For ສະບາຍດີຫຼາຍ it is `sbdl`.
    2. Write `"# my note`npatch:`n  `"menu/page_size`": 7`n"` (LF) to the custom file. Then `/kaoke-select-key enter` exits 0, and the file equals the hand text plus the managed lines. `build\lao_karaoke.schema.yaml` contains `lua_processor@*kaoke_space` and `page_size: 7`. `.bak` equals the hand text.
    3. `/kaoke-select-key space` exits 0. The file equals the hand text byte-for-byte, and the build schema has no `lua_processor`.
    4. `/kaoke-add-phrase khj ຂ້ອຍຮັກເຈົ້າ` exits 0. The phrase file has the line `ຂ້ອຍຮັກເຈົ້າ<TAB>khj`.
    5. `/kaoke-add-phrase KHJ ຂ້ອຍ` exits 4. A full word containing a tab exits 4. Neither changes the file.
    6. With the custom file set to `patch: {"menu/page_size": 7}`, `/kaoke-select-key enter` exits 3 and the file is unchanged.
    7. `$InstallDir\data\lua\kaoke_space.lua` exists.

- [ ] **Step 2: Push and see `cpp-unit` and `install-smoke` fail.**
- [ ] **Step 3: Implement** `KaokeSave.cpp`, `KaokeCli.cpp`, `DeployAndVerify`, the dispatch in `Run()`, and the project file entries.
- [ ] **Step 4: Push and see green.** `cpp-unit`, `build`, and `install-smoke` on both runners must pass. A FIELD-1 HKL flake may be re-run once; it is a known item.
- [ ] **Step 5: Commit.**
  - Fork: `kaoke: settings save with rollback and /kaoke-* command-line actions`.
  - Main repo: `smoke: settings command-line actions; bump weasel`.

---

### Task 6: The settings window, the tray entry and the docs

**Files (fork):**
- Create: `WeaselDeployer/KaokeSettingsDialog.h` and `.cpp`
- Create: `WeaselDeployer/KaokePhraseDialog.h` and `.cpp`
- Modify:
  - `WeaselDeployer/WeaselDeployer.rc` (UTF-16 LE; keep that encoding): add dialogs `IDD_KAOKE_SETTINGS` and `IDD_KAOKE_PHRASE`, with `FONT 9, "Leelawadee UI"`;
  - `resource.h`;
  - `WeaselDeployer.cpp`;
  - `Configurator.h` and `Configurator.cpp`;
  - `.vcxproj` and `.filters`.

**Files (main repo):**
- Modify:
  - `docs/testing/manual-install-test.md`: new §16, in Thai like §15;
  - `docs/release/signoff/TEMPLATE.md`: row 16;
  - `README.md`: a short "ຕັ້ງຄ່າ / Settings" paragraph;
  - `.github/workflows/ci.yml` and `build-installer.yml`: remove `feat/kaoke-settings` from `push.branches`;
  - the submodule pointer.

**Interfaces:**
- Consumes:
  - Tasks 2–5;
  - `Configurator::DeployAndVerify()`;
  - the existing `UIStyleSettings` and `UIStyleSettingsDialog`, through a new `bool Configurator::ConfigureStyle()`. It returns true when the style was saved through levers, and the window then deploys on Save.
- Produces:
  - `int Configurator::Run(bool installing)`: when `installing == false`, it shows `KaokeSettingsDialog`. The `/install` path keeps today's first-run dialogs.
  - `constexpr wchar_t kSettingsTitle[] = L"Kaoke Typing – ຕັ້ງຄ່າ";`
- **Labels (verbatim; native review pending):**
  - Window: "Kaoke Typing – ຕັ້ງຄ່າ".
  - Group "ປຸ່ມເລືອກຄຳ / Select key".
  - Radios "Space", "Enter", "ທັງສອງ / Both".
  - List columns "ຄຳຫຍໍ້ / Short word" and "ຄຳເຕັມ / Full word".
  - Buttons "ເພີ່ມ / Add", "ແກ້ໄຂ / Edit", "ລຶບ / Delete", "ຕາຕະລາງ ພະຍັນຊະນະ ແລະ ຕົວສະກົດ", "ຮູບແບບ / Style…", "ບັນທຶກ / Save", "ຍົກເລີກ / Cancel", "ເປີດໂຟນເດີ / Open folder".
  - Phrase dialog fields "ຄຳເຕັມ / Full word" and "ຄຳຫຍໍ້ / Short word", and the checkbox "ເຕີມອັດຕະໂນມັດ / Auto-fill".
  - No 📖 emoji: GDI buttons do not draw colour emoji reliably. This is a ruling against the spec's mock-up.
- **Behaviour:**
  - **Opening (R2).** Read both user files.
    - If the custom file is refused, disable the radios.
    - If the phrase file is refused, disable the table and its buttons.
    - In either case, show the reason in a status line and show **ເປີດໂຟນເດີ**, which runs `ShellExecuteW` on the absolute user-folder path.
  - **Dictionaries.** Load both dictionaries once, from `WeaselSharedDataPath()`. If either is missing, there are no suggestions and no R4 warning.
  - **Phrase dialog, while the Full word changes.**
    - Refill the Short word combo box (`CBS_DROPDOWN`) list with the suggestions.
    - If Auto-fill is checked and the user has not typed their own Short word, set the text to the first suggestion, or to empty if there is none.
    - Typing in the combo box (`CBN_EDITCHANGE`) marks the Short word as the user's own while its text is non-empty.
  - **Warnings.**
    - An invalid input disables OK.
    - A duplicate warns: "ຄຳຫຍໍ້ນີ້ມີແລ້ວ / already used".
    - A code that exists in a dictionary (R4) warns: "ຄຳຫຍໍ້ນີ້ກົງກັບການສະກົດປົກກະຕິ / also a normal spelling — your shortcut will appear in its list".
  - **Save (R6).**
    1. Move the focus to the list view, so the composition in an edit box ends.
    2. Disable every control and show the wait cursor.
    3. Run `SaveAndDeploy(changes, [&]{ return configurator.DeployAndVerify(); })` on a `std::thread`. Post `WM_APP + 1` with the outcome.
    4. On `kSaved`, close the window.
    5. Otherwise re-enable the controls and show a message: "ບັນທຶກບໍ່ສຳເລັດ, ໄດ້ຄືນຄ່າເກົ່າແລ້ວ / Not saved; previous settings restored". For `kRestoreFailed`, add the user-folder path.
  - **Table button (R10).** `ShellExecuteW(NULL, L"open", <absolute KaokeTable.html>, NULL, NULL, SW_SHOWNORMAL)`.
  - **Single instance (R7).** In `_tWinMain`, when the exclusive mutex already exists and the command line is empty: `FindWindowW(NULL, kSettingsTitle)`, then `ShowWindow(SW_RESTORE)` and `SetForegroundWindow`, then return 0.

- [ ] **Step 1: Write manual test §16 first** (it is the test for this task). Its steps:
  1. Open Settings from the tray. The window and its Lao labels show correctly. Clicking Settings again brings the same window to the front.
  2. Choose Enter, Save, then in Notepad:
     - `sabaidi` then Enter gives ສະບາຍດີ;
     - `sabaidi` then Space gives `sabaidi `;
     - Shift gives raw text.
  3. Choose ທັງສອງ: Space and Enter both select. Choose Space: today's behaviour is back.
  4. Add a shortcut by typing ຂ້ອຍຮັກເຈົ້າ in Full word. With Auto-fill on, `khj` appears. Save, then type `khj` in Notepad and get ຂ້ອຍຮັກເຈົ້າ.
  5. Uncheck Auto-fill. The suggestion appears only in the drop-down. Edit the entry, delete it, and Save.
  6. Enter `sabaidi` as a short word: the R4 warning appears. Enter `KHJ`: OK is disabled.
  7. Type Lao in Full word and press Save immediately: no hang, and the IME still works.
  8. Click the table button: the table opens. Click Style…: the style dialog opens.
  9. Put `patch: {` in `lao_karaoke.custom.yaml`, then open Settings: the radios are disabled and the reason and Open folder are shown. The file is unchanged.

  Add row 16 to `TEMPLATE.md`.

- [ ] **Step 2: Implement** the dialogs, the resources, `Configurator::Run(false)`, `ConfigureStyle()`, and the single-instance handling.
- [ ] **Step 3: Push and see green.** `cpp-unit`, `build`, `install-smoke` (both runners), `CI test`, and the identity check must all pass.
- [ ] **Step 4: README and workflow cleanup.**
  - Add a README paragraph: Settings in the tray menu opens the window; what each select-key mode does; how to add a shortcut.
  - Remove `feat/kaoke-settings` from the workflows' `push.branches`.
- [ ] **Step 5: Commit.**
  - Fork: `kaoke: settings window (select key, shortcuts, table button) behind tray Settings`.
  - Main repo: `settings: manual test §16, README; bump weasel`.
