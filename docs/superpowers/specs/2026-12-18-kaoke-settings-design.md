# Kaoke Typing settings window: design

Date: 2026-12-18. Status: approved by the owner on 2026-12-18.

## Intent

The owner wants two things to be easy to do from inside the program, without editing files by hand:

1. **The select key.** Choose which key picks the highlighted Lao word: Space, Enter, or both.
2. **Personal shortcuts.** Add, edit and delete personal shortcut words, for example `khrj` → ຂ້ອຍຮັກເຈົ້າ. When adding one, the program **suggests a short word from the full word**. The user can pick the suggestion, type their own, or turn automatic filling off.

The settings window also gets a button that opens the Lao letter table page (ພະຍັນຊະນະ, ຕົວສະກົດ, …).

Both settings already work today through hand-edited files in the user folder:

- `lao_karaoke.custom.yaml`, a key_binder patch;
- `lao_karaoke_custom_phrase.txt`, lines of `word<TAB>code[<TAB>weight]`.

Both were verified in real librime on 2026-12-18. This project puts a window in front of them.

## Goals

- **Open from Settings.** The tray menu's **Settings (S)** opens a new "Kaoke Typing – ຕັ້ງຄ່າ" window. It replaces Weasel's schema and style configurator on that menu item.
- **Select key** (radio buttons, default **Space**):
  - **Space:** Space selects; Enter commits the typed Latin letters. This is today's behaviour.
  - **Enter:** Enter selects. Space commits the typed Latin letters followed by a space, so it never selects.
  - **ທັງສອງ / Both:** Space and Enter both select.
  - In every mode, Shift still commits the typed Latin letters as typed.
- **Shortcut table.** Two columns, **ຄຳຫຍໍ້ / Short word** and **ຄຳເຕັມ / Full word**, with **ເພີ່ມ / Add**, **ແກ້ໄຂ / Edit** and **ລຶບ / Delete** buttons.
  - The Add/Edit form has a Full word field and a Short word field.
    - The Full word field is a normal text box, so the user types Lao in it with Kaoke Typing itself.
    - Below the Short word field is a checkbox, **ເຕີມອັດຕະໂນມັດ / Auto-fill**, on by default.
  - Behaviour while the Full word changes:
    - With Auto-fill on, the Short word is filled with the suggestion, unless the user has already typed their own Short word.
    - With Auto-fill off, the suggestion appears as a selectable choice (for example a drop-down item or a "use: khj" link), and the field stays as the user left it.
- **Short-word suggestion** comes from the installed dictionary `data\lao_karaoke.dict.yaml`, which holds word → syllable codes, for example ສະບາຍດີ → `sa bai di`.
  - The Full word is split into dictionary words by greedy longest match, for example ຂ້ອຍ + ຮັກ + ເຈົ້າ.
  - The suggestion is the first letter of each syllable code, joined: `khj`. This is the same convention as the built-in `sbd` and `kj`.
  - If the Full word is already one dictionary word, its own syllables are used.
  - If any part is not in the dictionary, there is no suggestion and the user types the short word.
  - The suggestion logic is not reimplemented anywhere else; the dictionary is the only source.
- **Table button.** **📖 ຕາຕະລາງ ພະຍັນຊະນະ ແລະ ຕົວສະກົດ** opens `KaokeTable.html` from the install folder.
- **Save.** **ບັນທຶກ / Save** writes both settings, then deploys (the same deployment as the tray's Deploy). The new settings work without any further step. **ຍົກເລີກ / Cancel** discards the changes.

## Non-goals

- No change to the built-in shortcuts (`sbd`, `kj`, `y`, `h`) or to the dictionary.
- No import or export, and no sync of shortcuts across machines.
- Not every RIME option, such as page size or fuzzy spellings. Only the select key and shortcuts are in scope.
- Weasel's colour scheme dialog is not removed from the program. It remains reachable through a small **ຮູບແບບ / Style…** button in the new window, which reuses the existing UIStyleSettingsDialog.

## Anti-goals

- **No silent data loss.** Saving must not destroy what a user wrote by hand.
  - Comment lines and unrecognised lines in `lao_karaoke_custom_phrase.txt` are kept.
  - Keys in `lao_karaoke.custom.yaml` other than the ones this window manages are kept.
- **No network access**, consistent with the rest of the product.
- **No elevated rights.** The window runs as the signed-in user and writes only to the user folder `%AppData%\KaokeTyping`.
- **No breakage of today's default.** A user who never opens the window keeps exactly today's behaviour.

## Constraints

- **Built in the Weasel fork** (panngeun6531/kaoke-weasel, branch `kaoke`), in C++ with WTL like the existing deployer dialogs. Owner's choice: approach A.
- **Shipped inside the existing `KaokeDeployer.exe`.** No new executable and no new runtime. The window must work on x64 and ARM64.
- **`lao_karaoke.custom.yaml` stays a valid patch file** after every save. See the builder-check answer 1 for how it is written.
- **Validation:**
  - A Short word is 1–32 characters of `a–z`.
  - A Full word is not empty and has no tab or newline.
  - A duplicate Short word is allowed, because RIME then shows both candidates. The window warns about it but does not block it.
- **UI text** is Lao with short English labels. The Lao needs native-speaker review, as on the table page.

## Approaches considered

| Area | Option | Outcome |
| --- | --- | --- |
| Building the window | **A. Inside the fork, in C++/WTL, in KaokeDeployer.exe** | **Chosen by the owner.** Same toolchain, one binary, x64 and ARM64. |
| Building the window | B. A separate C#/.NET Framework 4.8 app | Rejected: a new language, toolchain and binary. |
| Building the window | C. A PowerShell or HTML front end | Rejected: it is fragile at writing files and deploying, and antivirus software often blocks it. |
| Short-word suggestion | **(1) Suggest the short word from the full word** | **Chosen by the owner.** |
| Short-word suggestion | (2) Suggest the full word from the short word | Not chosen. |
| Short-word suggestion | (3) Both | Not chosen. |
| Suggestion source | **The installed dictionary** | **Chosen.** It matches what the IME really types. |
| Suggestion source | A C++ port of `romanize.py` | Rejected: a second copy of the spelling rules would drift. |

## How the select key is applied (decided)

The window manages these key_binder patch entries in `lao_karaoke.custom.yaml`:

- **Space mode:** no managed entries. This is the default and has today's behaviour.
- **Enter mode:** Return while a menu is open sends the select key. Space while composing commits the raw input and then types a space.
- **Both mode:** Return while a menu is open sends the select key. Space is unchanged.

The exact librime binding syntax, such as `send` versus `send_sequence`, append versus replace, and avoiding a redirect loop between Space and Return, is left to the builder. RIME tests must prove each mode.

## Testability (decided)

- **Core logic is separate from the window** and has no UI dependencies:
  - the suggestion;
  - reading and writing the phrase file;
  - building the select-key patch.
- **Command-line actions** expose the core in `KaokeDeployer.exe`, so CI can test it without driving the window:
  - `/kaoke-suggest <word>` prints the suggestion;
  - `/kaoke-select-key space|enter|both` applies the setting and deploys;
  - `/kaoke-add-phrase <code> <word>` adds a shortcut.
- **RIME behaviour of each select-key mode** is tested in the Python harness (`tools/rime_session.py`). The tests use the exact patch text the C++ code writes, kept as one shared golden file in the repo, so the C++ output and the Python tests cannot drift.
- **Install-smoke** runs the command-line actions on the installed build. It checks:
  - the suggestion for ຂ້ອຍຮັກເຈົ້າ is `khj`;
  - the files are written correctly in the user folder;
  - another key in a hand-made `lao_karaoke.custom.yaml` survives a save.
- **Manual test section:** open Settings, switch modes, add and edit a shortcut with and without Auto-fill, use the table button, and check the result in Notepad.

## Left to the builder

- Dialog layout, control types, sizes, and Lao/English label wording (subject to native review).
- The exact key_binder syntax for each mode, proved by tests.
- The tokenisation details of greedy matching, such as tie-breaks and the maximum word length scanned.
- How the window shows a running deploy (a busy cursor or a short status line).

## Builder-check answers (calls made by Claude, for the owner to check)

1. **Writing the patch file.** `RimeLeversApi` cannot delete a key, and a plain `key_binder/bindings` patch would replace the schema's `-`/`=` paging bindings. Writing therefore works as follows:
   - The window reads and rewrites `lao_karaoke.custom.yaml` itself.
   - It manages only the `"key_binder/bindings/+"` append key, which keeps the schema's own bindings.
   - Inside that key it adds or removes only its own exact entries. Entries a user wrote there by hand are kept. Every other key in the file is kept.
   - Space mode removes the window's entries, and removes the key if it ends up empty.
2. **Space in Enter mode.** The target is to commit the typed Latin letters plus a space. The builder may try these, in this order:
   1. key_binder bindings (for example `send_sequence`);
   2. a small librime-lua processor shipped in `data\` (rime.dll includes Lua 5.4).

   If neither works, the fallback is that Space commits the typed Latin letters without the space. That case is recorded in the PR and the owner is told.
   - The schema may be changed, for example to add a processor, as long as Space mode keeps today's behaviour exactly.
   - *Planning note:* the shipped schema is not changed. Only in Enter mode does the window's patch insert the processor, through one more managed key, `"engine/processors/@before 1"`, in the same patch file and marked the same way. Users of Space and Both modes never load Lua.
3. **Command-line actions** run in-process.
   - They skip every message box, so CI can run them unattended.
   - They keep the existing unelevate hand-off. Writing into the user folder while elevated is the L1 hole that the hand-off closes. CI runners have UAC off, so the actions run in place there. (Corrected while planning; the first draft skipped the hand-off.)
   - They report through the exit code. `/kaoke-suggest <word> <out-file>` writes its result to a UTF-8 file instead of stdout.
4. **Several dictionary readings for one word** (for example ຮັກ = `hak` and `huk`):
   - The suggestion uses the reading with the highest weight.
   - If another reading gives a different short word, it is offered as an extra choice in the Short word drop-down. Auto-fill uses only the first.

## Security and risk review (requirements for the builder)

**What the feature touches.** The window runs as the signed-in user. It reads one file from the install folder: `data\lao_karaoke.dict.yaml`, which only administrators can change. It writes two files in the user's own folder, `%AppData%\KaokeTyping`, and then starts a deploy. It uses no network, no new privileges and no new third-party code. No text the user types into the window ever goes into a YAML file.

| # | Risk | Severity | Required mitigation (each one gets a test or a manual check) |
| --- | --- | --- | --- |
| R1 | **The IME stops working after a save.** A bad `lao_karaoke.custom.yaml` makes the deploy fail, and the user cannot type Lao. | High | Before writing, back up each file to `<name>.bak`. Write to a temporary file, then replace the original in one step (`MoveFileEx` with replace). If the deploy fails, restore both backups, deploy again, and tell the user. Install-smoke covers a save followed by typing `sabaidi`. |
| R2 | **The window destroys a file the user wrote by hand.** This would come from a hand-written YAML editor that misreads the file. | High | The window edits only the `"key_binder/bindings/+"` block it recognises. If the file has anything there it cannot parse exactly, it changes nothing, explains why, and offers to open the folder. Comments, other keys, UTF-8 encoding and line endings are kept byte-for-byte. Unit tests use tricky files: comments, other keys, user entries, a BOM, CRLF. |
| R3 | **Phrase-file injection.** A full word containing a tab or newline would create extra or broken lines. | Medium | This is blocked by validation: the short word must match `^[a-z]{1,32}$`, and the full word may contain no tab, CR, LF or other control characters. Its length is capped at 100 characters. Unit tests cover each rejected input. |
| R4 | **A shortcut hides a real word.** For example, a short word `sabaidi` with a high weight would push ສະບາຍດີ down the list. | Medium (usability) | If the short word is also a code in the dictionary, warn: "this short word is also a normal spelling; your shortcut will appear in its list". Saving is still allowed. Shortcuts get the same weight as today's custom phrases, not a higher one. |
| R5 | **Running Lua code** if the Lua processor route (builder-check answer 2) is used. librime-lua looks for scripts in the user folder before the install folder, so a script dropped in the user folder would run inside WeaselServer and could see typed keys. | Medium | Prefer plain key_binder; use Lua only if key_binder cannot do it, and record that in the PR. The Lua module gets a fixed, Kaoke-specific name and is shipped in `data\`. No `os`, `io` or network calls; reviewed line by line. This is not a new hole: a hand-written `custom.yaml` can already load Lua today. Any process able to write the user folder already runs as the user. |
| R6 | **Engine restarted mid-composition.** Save triggers a deploy while the settings window itself has a Kaoke composition open, which could hang or crash WeaselServer. | Medium | Commit or clear the composition, and disable the window's controls, before starting the deploy. The deploy runs the same way as the tray's Deploy, never inside a key handler. Manual test: type Lao in the Full word box, then press Save immediately. |
| R7 | **Two settings windows** overwrite each other's changes. | Low | Single instance: a second Settings click brings the open window to the front (named mutex plus window search). |
| R8 | **Command-line actions** (`/kaoke-*`) let any program running as the user change settings without the window. | Low | This gives no new power, since such a program can already edit these files. The actions accept only the fixed formats above and never run a shell or other program. `/kaoke-suggest` writes only the out-file it is given. |
| R9 | **Run elevated by an administrator**, the actions create files owned by Administrators in the user folder. | Low | The files inherit the folder's permissions, so the user can still edit them. The window path keeps Weasel's unelevate hand-off. The command-line actions are documented as for CI and testing. |
| R10 | **Path hijack** when opening the table or reading the dictionary. | Low | Use absolute paths built from the install folder that Weasel already resolves, never the current folder or `PATH`. The table opens with `ShellExecuteW` on that absolute `.html` path. |
| R11 | **Privacy.** Shortcut texts can be personal (names, phrases). | Low | They stay in plain text in the user folder, as today. The window and the actions never write shortcut text to logs (Weasel/glog logs, CI artefacts other than the test's own fixture). Nothing leaves the machine. |
| R12 | **Unsigned binary.** A changed `KaokeDeployer.exe` is still unsigned, so SmartScreen and antivirus warnings may appear. | Low (unchanged) | Same as today; signing is the existing SignPath backlog item. No new executable is added. |

**Residual risk accepted by this design:** the user folder is trusted. Anything that can already write `%AppData%\KaokeTyping` can change how Kaoke types, today and after this feature.

## Open for the owner

- None at this point.
