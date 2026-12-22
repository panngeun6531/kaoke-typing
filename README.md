# Kaoke Typing

[![CI](https://github.com/panngeun6531/kaoke-typing/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/panngeun6531/kaoke-typing/actions/workflows/ci.yml)
[![Build installer](https://github.com/panngeun6531/kaoke-typing/actions/workflows/build-installer.yml/badge.svg?branch=main)](https://github.com/panngeun6531/kaoke-typing/actions/workflows/build-installer.yml)

Kaoke Typing is a Lao keyboard for Windows. Type Lao the way people write it in
chat, with Latin letters (`sabaidi`), and get Lao script (ສະບາຍດີ).

[ພາສາລາວຢູ່ລຸ່ມນີ້ (Lao below)](#ພາສາລາວ) · [For developers](#for-developers)

## Download

- **Releases:** <https://github.com/panngeun6531/kaoke-typing/releases>. Download
  `kaoke-typing-<version>-installer.exe`. There is no release yet.
- **Test builds (for now):** open
  [Actions → Build installer](https://github.com/panngeun6531/kaoke-typing/actions/workflows/build-installer.yml),
  pick the newest green run on `main`, and download the artifact
  `kaoke-typing-installer` (a zip; you must be signed in to GitHub). Test builds
  are for testing only.

Optional check: the zip and each release also contain `SHA256SUMS`. In
PowerShell, `(Get-FileHash .\kaoke-typing-<version>-installer.exe).Hash.ToLower()`
must print the same value.

Kaoke Typing runs on Windows 10 and Windows 11 (64-bit). Windows 11 on ARM64
installs, and CI checks that, but it has not been tested on real ARM64 hardware
yet.

## Install

1. Run `kaoke-typing-<version>-installer.exe`.
2. Windows may show a blue window, **"Windows protected your PC"**, because the
   installer is not code-signed yet. Click **More info**, then **Run anyway**.
   (Your browser may also ask first: choose **Keep**.)
3. Windows asks for administrator permission: click **Yes**.
4. Click **Install**, then **Finish**. You do not need to restart.

For IT administrators: `kaoke-typing-<version>-installer.exe /S` installs
silently (also as SYSTEM, e.g. Intune or SCCM). The exit code is 0, or 3010
when Kaoke Typing was in use and a restart finishes the update. Each user gets
Kaoke Typing in their language list when they sign in.

## How to use it

1. Press **Win + Space** and choose **ລາວ – Kaoke Typing**.
2. Type Lao with Latin letters, for example `sabaidi`.
3. A list of Lao words appears. Press **Space** for the first word, or
   **1**–**9** for another one. **-** and **=** show the previous and next page.
4. Press **Shift** to switch to English letters (**ABC**). Press **Shift**
   again to go back to Lao.

**Learning.** Kaoke Typing remembers the words you choose. A word you pick
often moves up the list. What it learns stays on your computer, in
`%AppData%\KaokeTyping`.

**Typing single letters.** Type `` ` `` (the key left of 1) and then the sound,
for example `` `kh `` → ຂ ຄ. The full table is in Start menu → Kaoke Typing.
Finish the word with Space first, then type `` ` `` (a backtick typed right after a word is
typed as a plain backtick).

<!-- letters:begin -->

In letter mode, the codes below are typed after the `` ` `` key.

**Consonants**

| Letter | Name | Type |
| --- | --- | --- |
| ກ | ໄກ່ | `` `k `` |
| ຂ | ໄຂ່ | `` `kh `` |
| ຄ | ຄວາຍ | `` `kh `` |
| ງ | ງົວ | `` `ng `` |
| ຈ | ຈອກ | `` `j `` |
| ສ | ເສືອ | `` `s `` |
| ຊ | ຊ້າງ | `` `s `` |
| ຍ | ຍຸງ | `` `ny `` |
| ດ | ເດັກ | `` `d `` |
| ຕ | ຕາ | `` `t `` |
| ຖ | ຖົງ | `` `th `` |
| ທ | ທຸງ | `` `th `` |
| ນ | ນົກ | `` `n `` |
| ບ | ແບ້ | `` `b `` |
| ປ | ປາ | `` `p `` |
| ຜ | ເຜິ້ງ | `` `ph `` |
| ຝ | ຝົນ | `` `f `` |
| ພ | ພູ | `` `ph `` |
| ຟ | ໄຟ | `` `f `` |
| ມ | ແມວ | `` `m `` |
| ຢ | ຢາ | `` `y `` |
| ຣ | ຣົດ | `` `l `` |
| ລ | ລີງ | `` `l `` |
| ວ | ວີ | `` `v `` |
| ຫ | ຫ່ານ | `` `h `` |
| ອ | ໂອ | `` `o `` |
| ຮ | ເຮືອນ | `` `h `` |

**Combined consonants**

| Letter | Type |
| --- | --- |
| ໜ | `` `n `` |
| ໝ | `` `m `` |
| ຫງ | `` `ng `` |
| ຫຍ | `` `ny `` |
| ຫຼ | `` `l `` |
| ຫວ | `` `v `` |

**Final consonants (ຕົວສະກົດ)** (The sound a consonant makes at the end of a syllable, when typing whole words. In letter mode, type the consonant itself (see Consonants).)

| Letter | Code | Also accepted | Example |
| --- | --- | --- | --- |
| ກ | `k` | `g` | ຮັກ (hak) |
| ງ | `ng` |  | ລົງ (long) |
| ດ | `t` | `d` | ກົດ (kot) |
| ນ | `n` |  | ກິນ (kin) |
| ບ | `p` | `b` | ຂອບ (khop) |
| ມ | `m` |  | ລົມ (lom) |
| ຍ | `i` |  | ສະບາຍ (sabai) |
| ວ | `o` |  | ແລ້ວ (laeo) |

**Vowels** (the code is how the vowel sounds when you type whole words; no `` ` ``. To type a single vowel sign in letter mode, use `` ` `` + code: see Vowel signs below.)

| Form | Code | Example |
| --- | --- | --- |
| ◌ະ | `a` | ຈະ (ja) |
| ◌ັ◌ | `a` | ກັນ (kan) |
| ◌າ | `a` | ມາ (ma) |
| ◌ິ | `i` | ກິນ (kin) |
| ◌ີ | `i` | ດີ (di) |
| ◌ຶ | `ue` | ຂຶ້ນ (khuen) |
| ◌ື | `ue` | ມື (mue) |
| ◌ຸ | `u` | ຄຸນ (khun) |
| ◌ູ | `u` | ຮູ້ (hu) |
| ເ◌ະ | `e` | ເຕະ (te) |
| ເ◌ັ◌ | `e` | ເປັນ (pen) |
| ເ◌ | `e` | ເດ (de) |
| ແ◌ະ | `ae` | ແຕະ (tae) |
| ແ◌ັ◌ | `ae` | ແຕັນ (taen) |
| ແ◌ | `ae` | ແມ່ (mae) |
| ໂ◌ະ | `o` | ໂຕະ (to) |
| ໂ◌ | `o` | ໂຕ (to) |
| ◌ົ◌ | `o` | ກົດ (kot) |
| ◌ອ◌ | `o` | ຂອບ (khop) |
| ເ◌າະ | `o` | ເກາະ (ko) |
| ◌ັອ◌ | `o` | ຊັອນ (son) |
| ເ◌ິ | `oe` | ເງິນ (ngoen) |
| ເ◌ີ | `oe` | ເກີດ (koet) |
| ເ◌ຍ | `ia` | ເມຍ (mia) |
| ◌ຽ◌ | `ia` | ຮຽນ (hian) |
| ເ◌ືອ | `uea` | ເຮືອນ (huean) |
| ◌ົວ | `ua` | ຕົວ (tua) |
| ◌ວ◌ | `ua` | ສ່ວນ (suan) |
| ໄ◌ | `ai` | ໄປ (pai) |
| ໃ◌ | `ai` | ໃຈ (jai) |
| ເ◌ົາ | `ao` | ເຂົາ (khao) |
| ◌ຳ | `am` | ນຳ (nam) |
| ◌ໍ | `o` | ບໍ່ (bo) |

**Vowel signs**

| Letter | Type |
| --- | --- |
| ◌ະ | `` `a `` |
| ◌ັ | `` `a `` |
| ◌າ | `` `a `` |
| ◌ິ | `` `i `` |
| ◌ີ | `` `i `` |
| ◌ຶ | `` `ue `` |
| ◌ື | `` `ue `` |
| ◌ຸ | `` `u `` |
| ◌ູ | `` `u `` |
| ◌ົ | `` `o `` |
| ◌ໍ | `` `o `` |
| ໂ◌ | `` `o `` |
| ເ◌ | `` `e `` |
| ແ◌ | `` `ae `` |
| ໄ◌ | `` `ai `` |
| ໃ◌ | `` `ai `` |
| ◌ຳ | `` `am `` |
| ◌ຽ | `` `ia `` |

**Tone marks**

| Letter | Type |
| --- | --- |
| ◌່ | `` `ek ``, `` `mai `` |
| ◌້ | `` `tho ``, `` `mai `` |
| ◌໊ | `` `ti ``, `` `mai `` |
| ◌໋ | `` `jat ``, `` `mai `` |

**Other signs**

| Letter | Type |
| --- | --- |
| ◌໌ | `` `karan `` |
| ໆ | `` `yamok `` |
| ◌ຼ | `` `lo `` |

**Lao digits**

| Letter | Type |
| --- | --- |
| ໐ | `` `soun ``, `` `lek `` |
| ໑ | `` `nueng ``, `` `lek `` |
| ໒ | `` `song ``, `` `lek `` |
| ໓ | `` `sam ``, `` `lek `` |
| ໔ | `` `si ``, `` `lek `` |
| ໕ | `` `ha ``, `` `lek `` |
| ໖ | `` `hok ``, `` `lek `` |
| ໗ | `` `jet ``, `` `lek `` |
| ໘ | `` `paet ``, `` `lek `` |
| ໙ | `` `kao ``, `` `lek `` |

<!-- letters:end -->

**Store apps.** In apps from the Microsoft Store (for example Sticky Notes, or
search in the Start menu), Kaoke Typing types plain English letters until its
background program is running. That program starts when you sign in to
Windows, or after you type with Kaoke Typing once in any desktop app, such as
Notepad. From then on, Store apps type Lao too.

**Settings (ຕັ້ງຄ່າ).** Right-click the Kaoke Typing icon in the taskbar and
choose **Settings**. The window **Kaoke Typing – ຕັ້ງຄ່າ** opens (choosing
Settings again brings the same window to the front). Its Lao text is
shown in Phetsarath OT (Saysettha OT or Leelawadee UI when Phetsarath OT is
not installed; Kaoke Typing installs no font) and its English text in Times
New Roman. The title bar and message boxes keep the Windows font.

- **ປຸ່ມເລືອກຄຳ / Select key** sets the key that picks the first word:
  - **Space** (the default, as before): Space picks the word; Enter types the
    Latin letters as you typed them.
  - **Enter**: Enter picks the word; Space types the Latin letters and a space.
  - **ທັງສອງ / Both**: Space and Enter both pick the word.

  **1**–**9** and **Shift** work as before in every mode.
- **Shortcuts.** Click **ເພີ່ມ / Add** and type the Lao text in **ຄຳເຕັມ / Full
  word**, for example ຂ້ອຍຮັກເຈົ້າ. With **ເຕີມອັດຕະໂນມັດ / Auto-fill** on, the
  **ຄຳຫຍໍ້ / Short word** is filled in from the first letter of each syllable
  (`khj`); other suggestions are in its drop-down list, or type your own
  (letters a–z, up to 32). Click OK, then **ບັນທຶກ / Save**. Typing `khj` now
  offers ຂ້ອຍຮັກເຈົ້າ. The window warns when a short word is already used, or
  when it is also a normal spelling (the shortcut then appears in that word's
  list too). **ແກ້ໄຂ / Edit** and **ລຶບ / Delete** change or remove a shortcut.
- **ບັນທຶກ / Save** writes `lao_karaoke.custom.yaml` and
  `lao_karaoke_custom_phrase.txt` in `%AppData%\KaokeTyping` (the old file is
  kept as `.bak`) and reloads Kaoke Typing. If that fails, the previous files
  are put back. If one of these files is a symbolic link, saving replaces the
  link with a regular file (the `.bak` keeps the old content). **ຍົກເລີກ /
  Cancel** changes nothing; it asks first if you have unsaved changes.
- **ຕາຕະລາງ ພະຍັນຊະນະ ແລະ ຕົວສະກົດ** opens the letter table, and
  **ຮູບແບບ / Style…** chooses the colours of the word list.
- If you edited one of these files by hand and the window cannot read it
  exactly, the window leaves that file alone: it shows why, greys out that
  part and offers **ເປີດໂຟນເດີ / Open folder**.

## Privacy

- What you type never leaves your computer. Kaoke Typing does not send your
  text, your words or your learned data anywhere.
- The only network use is checking for a new version. Automatic checking is
  **off** by default: Kaoke Typing checks only when you choose **Check for
  updates** in the menu of its taskbar icon.

## Uninstall

Open **Settings → Apps → Installed apps → Kaoke Typing → Uninstall**.

- Your learned words stay in `%AppData%\KaokeTyping`, so a later install
  starts where you left off. Delete that folder yourself if you want them gone.
- Windows may keep **ລາວ** (Lao) in your language list. Remove it in
  **Settings → Time & language → Language & region** if you do not need it.
- Sometimes Windows asks for a restart, to delete a file that a program still
  uses.

## Using it with Weasel

Kaoke Typing is built on [RIME](https://rime.im/) and the Weasel input method,
but it is a separate program. It uses its own folders, settings and Windows
registration, so you can install it next to Weasel. Installing or uninstalling
one does not change the other, and your Weasel data (`%AppData%\Rime`) is not
touched.

## License

Kaoke Typing is free software under the GNU General Public License, version 3
(GPL-3.0, see [LICENSE](LICENSE)). The notes of each release link the exact
source code it was built from: this repository and the Weasel fork
[kaoke-weasel](https://github.com/panngeun6531/kaoke-weasel). Third-party
licences are in [installer/third_party](installer/third_party).

## ພາສາລາວ

> **ໝາຍເຫດ:** ພາກພາສາລາວນີ້ຍັງບໍ່ໄດ້ໃຫ້ຄົນລາວກວດ. ຄວນໃຫ້ຜູ້ທີ່ເວົ້າພາສາລາວເປັນພາສາແມ່ກວດກ່ອນ.
> (Note: this Lao text has not been reviewed yet. A native Lao speaker should
> review it.)

**Kaoke Typing ແມ່ນຫຍັງ?** Kaoke Typing ແມ່ນໂປຣແກຣມພິມພາສາລາວສຳລັບ Windows.
ທ່ານພິມພາສາລາວດ້ວຍຕົວອັກສອນອັງກິດ ຄືກັບທີ່ພິມໃນແຊັດ (ເຊັ່ນ `sabaidi`)
ແລ້ວໂປຣແກຣມຈະປ່ຽນເປັນຕົວໜັງສືລາວ (ສະບາຍດີ).

**ດາວໂຫຼດ.** ດາວໂຫຼດໄຟລ໌ `kaoke-typing-<ເວີຊັນ>-installer.exe` ຈາກໜ້າ
[Releases](https://github.com/panngeun6531/kaoke-typing/releases). ຕອນນີ້ຍັງບໍ່ມີລຸ້ນທາງການ.
ລຸ້ນທົດລອງຢູ່ໃນ [GitHub Actions](https://github.com/panngeun6531/kaoke-typing/actions/workflows/build-installer.yml)
(ຕ້ອງເຂົ້າສູ່ລະບົບ GitHub).

**ຕິດຕັ້ງ.**

1. ເປີດໄຟລ໌ `kaoke-typing-<ເວີຊັນ>-installer.exe`.
2. ຖ້າ Windows ສະແດງໜ້າຕ່າງສີຟ້າ **"Windows protected your PC"**: ກົດ **More info**
   ແລ້ວກົດ **Run anyway**. (ໂປຣແກຣມນີ້ຍັງບໍ່ມີລາຍເຊັນດິຈິຕອນ.)
3. ເມື່ອ Windows ຖາມສິດຜູ້ດູແລລະບົບ ໃຫ້ກົດ **Yes**.
4. ກົດ **Install** ແລ້ວກົດ **Finish**. ບໍ່ຈຳເປັນຕ້ອງເປີດເຄື່ອງໃໝ່.

**ວິທີໃຊ້.**

1. ກົດ **Win + Space** ແລ້ວເລືອກ **ລາວ – Kaoke Typing**.
2. ພິມພາສາລາວດ້ວຍຕົວອັກສອນອັງກິດ ເຊັ່ນ `sabaidi`.
3. ຈະມີລາຍການຄຳລາວຂຶ້ນມາ. ກົດ **Space** ເພື່ອເລືອກຄຳທຳອິດ ຫຼື ກົດເລກ **1**–**9**
   ເພື່ອເລືອກຄຳອື່ນ.
4. ກົດ **Shift** ເພື່ອປ່ຽນໄປພິມຕົວອັກສອນອັງກິດ (**ABC**). ກົດ **Shift** ອີກເທື່ອໜຶ່ງເພື່ອກັບມາພິມລາວ.

**ພິມຕົວອັກສອນດ່ຽວ.** ກົດ `` ` `` (ປຸ່ມຢູ່ເບື້ອງຊ້າຍຂອງເລກ 1) ແລ້ວພິມສຽງ ເຊັ່ນ `` `kh `` → ຂ ຄ.
ຕາຕະລາງເຕັມຢູ່ທີ່ Start menu → Kaoke Typing ແລະ ຢູ່ໃນຕາຕະລາງໃນພາກພາສາອັງກິດ "How to use it".
ພິມຄຳໃຫ້ຈົບດ້ວຍ Space ກ່ອນ ແລ້ວຈຶ່ງພິມ `` ` ``.

**ການຮຽນຮູ້.** ໂປຣແກຣມຈື່ຄຳທີ່ທ່ານເລືອກ. ຄຳທີ່ທ່ານເລືອກເລື້ອຍໆ ຈະຂຶ້ນມາກ່ອນ.
ຂໍ້ມູນນີ້ຢູ່ໃນຄອມພິວເຕີຂອງທ່ານເທົ່ານັ້ນ (`%AppData%\KaokeTyping`).

**ແອັບຈາກ Microsoft Store.** ໃນແອັບຈາກ Microsoft Store (ເຊັ່ນ Sticky Notes ຫຼື ການຄົ້ນຫາໃນ
Start) Kaoke Typing ຈະພິມເປັນຕົວອັກສອນອັງກິດທຳມະດາ ຈົນກວ່າໂປຣແກຣມເບື້ອງຫຼັງຂອງມັນຈະເລີ່ມເຮັດວຽກ.
ໂປຣແກຣມນີ້ເລີ່ມເອງເມື່ອທ່ານເຂົ້າສູ່ລະບົບ Windows ຫຼື ຫຼັງຈາກທ່ານພິມດ້ວຍ Kaoke Typing
ໃນແອັບທົ່ວໄປ (ເຊັ່ນ Notepad) ເທື່ອໜຶ່ງ. ຫຼັງຈາກນັ້ນ ແອັບຈາກ Store ກໍພິມລາວໄດ້.

**ຕັ້ງຄ່າ.** ຄລິກຂວາທີ່ໄອຄອນ Kaoke Typing ໃນ taskbar ແລ້ວເລືອກ **Settings**.
ໃນ **ປຸ່ມເລືອກຄຳ** ທ່ານເລືອກໄດ້ວ່າຈະໃຊ້ປຸ່ມໃດເລືອກຄຳທຳອິດ: **Space** (ຄືເກົ່າ), **Enter**
ຫຼື **ທັງສອງ**. ເພື່ອເພີ່ມຄຳຫຍໍ້: ກົດ **ເພີ່ມ**, ພິມ **ຄຳເຕັມ** (ເຊັ່ນ ຂ້ອຍຮັກເຈົ້າ),
**ຄຳຫຍໍ້** ຈະຂຶ້ນມາເອງ (`khj`) ຫຼື ທ່ານພິມເອງ (a–z), ກົດ OK ແລ້ວກົດ **ບັນທຶກ**.
ຈາກນັ້ນພິມ `khj` ຈະໄດ້ ຂ້ອຍຮັກເຈົ້າ.

**ຄວາມເປັນສ່ວນຕົວ.** ສິ່ງທີ່ທ່ານພິມບໍ່ອອກໄປນອກຄອມພິວເຕີຂອງທ່ານ. ໂປຣແກຣມໃຊ້ອິນເຕີເນັດ
ສະເພາະເພື່ອກວດຫາລຸ້ນໃໝ່ເທົ່ານັ້ນ. ການກວດອັດຕະໂນມັດປິດໄວ້ເປັນຄ່າເລີ່ມຕົ້ນ: ໂປຣແກຣມຈະກວດ
ກໍຕໍ່ເມື່ອທ່ານເລືອກ **Check for updates** ຈາກໄອຄອນຂອງ Kaoke Typing ໃນ taskbar.

**ຖອນການຕິດຕັ້ງ.** ໄປທີ່ **Settings → Apps → Installed apps → Kaoke Typing → Uninstall**.
ຄຳທີ່ໂປຣແກຣມຈື່ໄວ້ຍັງຢູ່ໃນ `%AppData%\KaokeTyping`. ຖ້າບໍ່ຕ້ອງການແລ້ວ ທ່ານລຶບໂຟນເດີນີ້ເອງໄດ້.

**ໃຊ້ຮ່ວມກັບ Weasel.** ຖ້າທ່ານມີ Weasel ຢູ່ແລ້ວ ກໍໃຊ້ທັງສອງໄດ້. Kaoke Typing
ມີໂຟນເດີ ແລະ ການຕັ້ງຄ່າຂອງຕົນເອງ ແລະ ບໍ່ປ່ຽນແປງຫຍັງໃນ Weasel.

**ໃບອະນຸຍາດ.** Kaoke Typing ເປັນຊອບແວເສລີ ພາຍໃຕ້ໃບອະນຸຍາດ GPL-3.0.

## For developers

- Repository: <https://github.com/panngeun6531/kaoke-typing>
- Weasel fork (frontend): <https://github.com/panngeun6531/kaoke-weasel> (branch `kaoke`).
  `weasel/` is a git submodule; fetch it with `git submodule update --init weasel`.

What is here: the Lao dictionary builder (`dict-builder/`), the RIME schema
(`schema/`), the installer (`installer/kaoke.nsi`, `installer/prepare_data.py`)
and tools and tests (`tools/`).

**Build.** The installer is built by CI only:
[.github/workflows/build-installer.yml](.github/workflows/build-installer.yml)
builds the Weasel fork (x86, x64, ARM and ARM64) and the NSIS installer on
every push and pull request, then the `install-smoke` job installs, upgrades
and uninstalls it on Windows x64 and ARM64 runners, as an admin and as SYSTEM
([tools/ci_install_smoke.ps1](tools/ci_install_smoke.ps1)). A `v<a.b.c>` tag
publishes a release, but only with a committed manual-test sign-off
([docs/release/signoff/TEMPLATE.md](docs/release/signoff/TEMPLATE.md)).

**Tests.**

    .venv\Scripts\python.exe -m pytest dict-builder/tests tools/tests installer/tests
    .venv\Scripts\python.exe tools/check_identity.py weasel installer --allow-file tools/identity_allow.txt
    .venv\Scripts\python.exe tools/check_winsparkle.py weasel

The RIME tests need `librime/` (see `tools/get_librime.ps1`); without it they
are skipped. Try typing:

    .venv\Scripts\python.exe tools/try_typing.py sabaidi khrit   # candidates per word
    .venv\Scripts\python.exe tools/try_typing.py                 # interactive; empty line quits

**Docs.**

- Design spec: [docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md](docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md)
- Plan 1 (dictionary and schema): [docs/superpowers/plans/2026-12-14-plan1-lao-dictionary-and-schema.md](docs/superpowers/plans/2026-12-14-plan1-lao-dictionary-and-schema.md)
- Plan 2 (Weasel fork and installer): [docs/superpowers/plans/2026-12-14-plan2-weasel-fork-and-installer.md](docs/superpowers/plans/2026-12-14-plan2-weasel-fork-and-installer.md)
- Identity, registration and IPC security: [docs/identity.md](docs/identity.md)
- Manual install test (before every release): [docs/testing/manual-install-test.md](docs/testing/manual-install-test.md)
- Releases: [docs/release/update-signing.md](docs/release/update-signing.md),
  [docs/release/signpath.md](docs/release/signpath.md),
  [docs/release/signoff/TEMPLATE.md](docs/release/signoff/TEMPLATE.md)
- Guide for the Lao helper filling the golden set: [docs/helpers/golden-guide.md](docs/helpers/golden-guide.md)
