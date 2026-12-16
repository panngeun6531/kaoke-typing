# แผนที่ 2: Fork Weasel + ตัวติดตั้ง Kaoke Typing — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ได้ไฟล์ `kaoke-typing-<version>-installer.exe` ที่ติดตั้ง IME ชื่อ "Kaoke Typing" ไว้ใต้ภาษาลาวของ Windows ใช้ schema `lao_karaoke` จากแผนที่ 1 และติดตั้งร่วมกับ Weasel ตัวจริงในเครื่องเดียวกันได้โดยไม่ชนกัน

**Architecture:** Fork `rime/weasel` แท็ก 0.17.4 ไปเป็น repo `kaoke-weasel` แล้วผูกเป็น git submodule ที่ `weasel/` (ตาม spec 5.1) แก้ fork ใน branch `kaoke` ใช้เปลี่ยนตัวตนทั้งหมด (GUID, รีจิสทรี, ช่อง IPC, โฟลเดอร์ข้อมูล) เปลี่ยนภาษาที่ลงทะเบียนเป็นลาว และเปลี่ยนแบรนด์ ตัวติดตั้ง NSIS ของเราอยู่ที่ `installer/` ส่วนการ build ทั้งหมดทำบน GitHub Actions (windows-2022, VS2022) เพราะเครื่องพัฒนาไม่มี C++ toolchain

**Tech Stack:** C++ (Weasel/TSF), NSIS 3, Python 3.13 (สคริปต์เตรียมข้อมูลและตรวจตัวตน), GitHub Actions, librime 1.13.x (ดึงด้วย `get-rime.ps1` ของ Weasel)

**Spec:** [docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md](../specs/2026-12-14-lao-karaoke-ime-design.md) (ข้อ 3, 5.4, 6, 7)
**สิ่งที่ส่งต่อมาจากแผนที่ 1:** [2026-12-14-plan1-followups.md](2026-12-14-plan1-followups.md)

## Global Constraints

- ชื่อที่แสดง: **"Kaoke Typing"** ทุกที่ (รายการภาษาของ Windows, ถาดระบบ, ตัวติดตั้ง, Settings → Apps)
- ภาษาที่ลงทะเบียน: **Lao (lo-LA), LANGID `0x0454`** = `MAKELANGID(LANG_LAO, SUBLANG_LAO_LAO)` ห้ามลงทะเบียนภาษาจีนเหลืออยู่
- รองรับ Windows 8.1–11 บน x86, x64 และ ARM64
- **ต้องอยู่ร่วมกับ Weasel ตัวจริงได้:** ห้ามใช้ CLSID/GUID, named pipe, IPC window class, mutex, รีจิสทรีคีย์ (`Software\Rime`, `Software\Rime\Weasel`), uninstall key, โฟลเดอร์ติดตั้ง หรือโฟลเดอร์ข้อมูลผู้ใช้ (`%AppData%\Rime`) ชุดเดียวกับ Weasel และตัวติดตั้ง/ตัวถอนการติดตั้งของเรา**ห้ามแตะ**คีย์หรือโฟลเดอร์ของ Weasel
- ค่าตัวตนใหม่ (ใช้ค่านี้เท่านั้น): รีจิสทรี `Software\KaokeTyping`, โฟลเดอร์ข้อมูลผู้ใช้ `%AppData%\KaokeTyping`, โฟลเดอร์ติดตั้ง `$PROGRAMFILES64\KaokeTyping` (x86: `$PROGRAMFILES\KaokeTyping`), uninstall key `Software\Microsoft\Windows\CurrentVersion\Uninstall\KaokeTyping`, pipe `KaokeTypingNamedPipe`, IPC window `KaokeTypingIPCWindow_1.0`, code name `KaokeTyping`
- **ชื่อไฟล์ไบนารีต้องไม่ซ้ำ Weasel (เพิ่มจาก review Task 2):** Weasel ติดตั้ง `weasel.dll`/`weaselx64.dll`/`weaselARM64X.dll` ลง system directory และใช้ชื่อ exe ใน registry (เช่น WER `LocalDumps\WeaselServer.exe`) ชื่อเดิมจึงทำให้ติดตั้ง/ถอน Kaoke แล้วทับหรือลบของ Weasel ตัวจริง ชื่อใหม่ (ใช้ค่านี้เท่านั้น): `kaoke.dll`, `kaokex64.dll`, `kaokeARM64X.dll`, `KaokeServer.exe`, `KaokeDeployer.exe`, `KaokeSetup.exe` (เปลี่ยนใน Task 3 ผ่าน `TargetName` ของโปรเจกต์และทุกที่ที่อ้างถึง และ Task 6 ใช้ชื่อเหล่านี้ใน `kaoke.nsi`) (แก้ใน fix wave M2: ชื่อในโฟลเดอร์ระบบจริง ๆ คือ x64: System32 `kaoke.dll` (ตัว x64) และ SysWOW64 `kaoke.dll` (ตัว x86); ARM64: System32 `kaoke.dll` (ตัว redirect ARM64X), `kaokex64.dll`, `kaokeARM64.dll` และ SysArm32 `kaoke.dll` (ตัว ARM32) ดู `docs/identity.md`)
- ข้อความที่ผู้ใช้พิมพ์ต้องไม่ออกจากเครื่อง ข้อยกเว้นเดียวคือการเช็กอัปเดตของ WinSparkle ซึ่งต้องชี้ไปที่ GitHub Releases ของ `kaoke-typing` และปิดได้จากเมนู
- **ความปลอดภัยของการอัปเดต (จาก security review, D1):** IME โหลดเข้าทุกโปรแกรมและตัวติดตั้งรันเป็น admin ดังนั้นการอัปเดตที่ไม่ได้ตรวจลายเซ็นจะเปิดทางให้ส่ง keylogger ได้ ข้อบังคับมีดังนี้:
  - WinSparkle ต้องตรวจลายเซ็น **EdDSA (Ed25519)** ของไฟล์อัปเดตทุกครั้ง โดยฝัง public key ไว้ใน resource ชื่อ `EdDSAPub` ชนิด `EDDSA` ของ WeaselServer (`EdDSAPub EDDSA {"<base64 public key>"}`)
  - **Weasel 0.17.4 bundle WinSparkle 0.6.0 ซึ่งรองรับแค่ DSA** (EdDSA ต้องใช้ 0.9.0 ขึ้นไป) ถ้าใส่ `EdDSAPub` ใน build ที่ยังเป็น 0.6.0 จะถูกเมินเงียบๆ และไม่ตรวจอะไรเลย ดังนั้นต้องอัปเกรด WinSparkle เป็น 0.9.x ก่อน (Task 6 Step 2a) และต้องมีการตรวจใน CI ว่าเวอร์ชัน ≥ 0.9 และ `.rc` มีบรรทัด `EdDSAPub EDDSA`
  - private key อยู่ใน GitHub secret `WINSPARKLE_EDDSA_PRIVATE_KEY` ของ environment `release` ซึ่งตั้งให้ต้องมีผู้อนุมัติ ห้ามเก็บไว้ใน repo หรือ log
  - **การเช็กอัปเดตอัตโนมัติปิดเป็นค่าเริ่มต้น** จนกว่าตัวติดตั้งจะเซ็นด้วย code signing (SignPath) ผู้ใช้กด "Check for updates" เองได้
- **โฟลเดอร์ติดตั้งตายตัว (D3):** `kaoke*.dll` ถูกโหลดเข้าทุกโปรเซส จึงต้องติดตั้งใต้ Program Files เท่านั้น ตัวติดตั้งไม่มีหน้าเลือกโฟลเดอร์ และไม่สนใจ `/D=`
- **CI ที่ปล่อย release (D2):** แยก job ที่ build (สิทธิ์ `contents: read`) ออกจาก job ที่ publish (`contents: write` และ environment `release`) pin action ทุกตัวเป็น commit SHA และตรวจ SHA-256 ของทุกไฟล์ที่ดาวน์โหลด (boost, NSIS, librime ผ่าน `get-rime.ps1`, prelude)
- UI ของ Weasel เป็นภาษาอังกฤษโดยค่าเริ่มต้น
- ตัวติดตั้งต้องมีไฟล์ต่อไปนี้: `lao_karaoke.schema.yaml`, `lao_karaoke.dict.yaml`, `lao_karaoke_abbrev.schema.yaml`, `lao_karaoke_abbrev.dict.yaml`, ไฟล์ prelude (`default.yaml` ที่สร้างให้ schema_list มีแค่ `lao_karaoke`, `key_bindings.yaml`, `punctuation.yaml` ใช้ SHA เดียวกับที่ pin ใน `tools/rime_eval.py`), `LICENSE` (GPL-3.0), `dict-builder/sources/LICENSES.md` และ `dict-builder/sources/licenses/*`
- ห้ามรวม `rime-work/`, `librime/` ของการทดสอบ, plum, `rime-install.bat`, curl, 7z, opencc และ preview ของ Weasel ไว้ในตัวติดตั้ง
- `default.custom.yaml` ต้อง**ไม่ถูกติดตั้ง** เพราะเป็นของผู้ใช้และ Kaoke Settings (แผนที่ 3) ให้ตั้ง schema_list ผ่าน `default.yaml` ที่สร้างขึ้นแทน
- งานใน fork ต้อง commit ใน branch `kaoke` ของ `kaoke-weasel` และ repo หลักชี้ submodule ไปที่ commit นั้น

## Review Focus

1. **เครื่องที่มี Weasel ตัวจริงอยู่แล้ว:** ติดตั้ง Kaoke Typing แล้ว Weasel ต้องยังทำงานได้ และถอนการติดตั้ง Kaoke แล้ว Weasel กับข้อมูลใน `%AppData%\Rime` ต้องอยู่ครบ ทดสอบใน Task 3 (ตรวจตัวตนแบบสแตติก) และ Task 7 (ทดสอบด้วยมือ)
2. **ติดตั้งทับเวอร์ชันเก่า (อัปเกรด):** ข้อมูลที่ระบบเรียนรู้ใน `%AppData%\KaokeTyping` ต้องอยู่ครบ ทดสอบใน Task 5 และ Task 7
3. **เครื่องที่ยังไม่มีภาษาลาวในรายการภาษา:** หลังติดตั้ง Kaoke Typing ต้องปรากฏให้เลือกด้วย Win+Space ได้ทันที ทดสอบใน Task 4 และ Task 7
4. **ติดตั้งแบบเงียบ** (`/S`) ซึ่งองค์กรใช้กระจายโปรแกรมให้หลายเครื่อง: ต้องติดตั้งครบและ deploy เสร็จโดยไม่มีหน้าต่างค้าง ทดสอบใน Task 5 และ Task 7
5. **ถอนการติดตั้งขณะ IME กำลังทำงาน:** ต้องไม่เหลือ service ค้างและไม่เหลือรายการในภาษาลาว ทดสอบใน Task 7

---

## โครงสร้างไฟล์

```text
weasel/                         # submodule → github.com/panngeun6531/kaoke-weasel (branch kaoke)
installer/
  kaoke.nsi                     # ตัวติดตั้ง (ดัดแปลงจาก weasel/output/install.nsi)
  prepare_data.py               # สร้าง installer/build/data/ จาก schema/ + prelude ที่ pin ไว้
  tests/test_prepare_data.py
  icons/                        # kaoke.ico (+ ขนาดอื่น) ที่สร้างจาก tools/make_icons.py
tools/
  check_identity.py             # สแกน weasel/ หา identity เดิมของ Weasel ที่ห้ามมี
  make_icons.py                 # สร้างไอคอนจากฟอนต์ Noto Sans Lao (OFL)
  tests/test_check_identity.py
docs/
  identity.md                   # GUID ใหม่ทั้งหมด + ค่าตัวตน (ห้ามเปลี่ยนหลังออกเวอร์ชันแรก)
  testing/manual-install-test.md
  release/signpath.md           # ขั้นตอนสมัคร SignPath (เจ้าของโปรเจกต์ทำ)
.github/workflows/
  ci.yml                        # (แผนที่ 1) + job ตรวจตัวตน
  build-installer.yml           # build Weasel fork + NSIS → artifact / GitHub Release
```

---

### Task 1: ตั้ง GitHub repo และ fork Weasel

**Files:**
- Modify: `.gitmodules` (สร้างใหม่), `README.md`
- Create: submodule `weasel/`

**Interfaces:**
- Produces: repo สาธารณะ `panngeun6531/kaoke-typing` ซึ่ง push `main` แล้ว, repo `panngeun6531/kaoke-weasel` ซึ่ง fork จาก `rime/weasel` และมี branch `kaoke` เริ่มที่แท็ก `0.17.4`, submodule `weasel/` ที่ชี้ไปที่ branch `kaoke`

- [x] **Step 1:** ตรวจว่าล็อกอินแล้วด้วย `gh auth status` (ต้องเห็น `Logged in` และ scope `workflow`) ถ้ายังไม่ล็อกอินหรือเชื่อมต่อไม่ได้ ให้หยุดแล้วรายงาน BLOCKED ห้ามล็อกอินแทนผู้ใช้ — **ทำแล้ว 2026-12-14:** บัญชี `panngeun6531` มี scope `workflow`
- [x] **Step 2:** สร้าง repo สาธารณะ `kaoke-typing` แล้ว `git push -u origin main` — **ทำแล้ว:** https://github.com/panngeun6531/kaoke-typing (ผู้ใช้สร้าง repo เอง, CI ผ่าน)
- [ ] **Step 3:** fork `rime/weasel` เป็น `kaoke-weasel` — **fork และเปลี่ยนชื่อแล้ว:** `panngeun6531/kaoke-weasel` มี `master` และแท็ก `0.17.4` (push เพิ่มเอง) ที่เหลือคือ clone ชั่วคราว สร้าง branch `kaoke` จากแท็ก `0.17.4` แล้ว push branch นั้น เครือข่ายไป GitHub หลุดบ่อย ให้ลองซ้ำหลายครั้ง (เช่น loop 8 รอบ) ก่อนรายงานว่าล้ม
- [ ] **Step 4:** `git submodule add -b kaoke https://github.com/panngeun6531/kaoke-weasel.git weasel` แล้ว `git submodule update --init --recursive` และตรวจว่าใน `weasel/` มี `weasel.sln`
- [ ] **Step 5:** รอให้ CI ของแผนที่ 1 รันบน GitHub แล้วดูผลด้วย `gh run watch` ผลที่คาด: ผ่านทุกขั้น ถ้าไม่ผ่าน ให้แก้ก่อนไป Task 2
- [ ] **Step 6:** เพิ่มลิงก์ repo และสถานะ CI ใน README แล้ว commit ข้อความ `chore: add kaoke-weasel submodule` และ push

---

### Task 2: ตัวตรวจตัวตน (`tools/check_identity.py`)

**Files:**
- Create: `tools/check_identity.py`, `tools/tests/test_check_identity.py`, `docs/identity.md`

**Interfaces:**
- Produces:
  - `LEGACY_PATTERNS: dict[str, str]` (ชื่อ → regex) ครอบคลุม: GUID เดิมทั้ง 4 ตัวจาก `weasel/WeaselTSF/Globals.cpp` ที่แท็ก 0.17.4 (เขียนเป็น regex ของรูปแบบ `{0x..., 0x..., ...}` ที่ใช้ในไฟล์นั้น), `WeaselNamedPipe`, `WeaselIPCWindow`, `Software\\\\Rime`, `%AppData%\\\\Rime`, `Uninstall\\\\Weasel`, `小狼毫`, `0x0804`/`0x0404` ในไฟล์ที่ลงทะเบียนภาษา (`WeaselSetup/imesetup.cpp`, `WeaselTSF/Globals.h`, `WeaselTSF/Register.cpp`)
  - `scan(root: Path, allow: set[str]) -> list[Finding]` โดย `Finding(path, line, pattern_name, text)` สแกนเฉพาะ `*.cpp *.h *.rc *.nsi *.bat *.ps1 *.js *.yaml` และข้าม `include/ctffunc.h`, `librime/`, `boost/`, `test/` รวมถึงไฟล์ที่อยู่ใน `allow`
  - CLI `python tools/check_identity.py weasel installer` จะ exit 1 พร้อมพิมพ์ทุก finding ถ้ามีรายการใดเหลืออยู่
- `docs/identity.md` เก็บ GUID ใหม่ 4 ตัว (สร้างด้วย `python -c "import uuid;print(uuid.uuid4())"`) และค่าตัวตนตาม Global Constraints พร้อมคำเตือนว่าห้ามเปลี่ยนหลังออกเวอร์ชันแรก

- [ ] **Step 1: เขียน test ที่ fail** โดยสร้าง tree จำลองใน `tmp_path` ไว้ทดสอบ:

```python
def test_detects_legacy_pipe(tmp_path):
    (tmp_path / "a.h").write_text('#define P L"WeaselNamedPipe"\n', encoding="utf-8")
    assert [f.pattern_name for f in scan(tmp_path, set())] == ["pipe"]
def test_detects_legacy_guid(tmp_path): ...      # วาง GUID เดิมจาก Globals.cpp ลงไป → พบ "clsid"
def test_detects_chinese_langid_only_in_registration_files(tmp_path):
    ...  # 0x0804 ใน WeaselSetup/imesetup.cpp → พบ; ใน WeaselUI/x.cpp → ไม่พบ
def test_clean_tree_passes(tmp_path):            # tree ที่ใช้ค่าใหม่ → []
def test_skips_ctffunc_and_allowlist(tmp_path): ...
def test_cli_exit_code(tmp_path): ...            # มี finding → 1, ไม่มี → 0
```

- [ ] **Step 2:** รัน `.venv/Scripts/python -m pytest tools/tests/test_check_identity.py -v` ต้อง FAIL
- [ ] **Step 3:** เขียน `check_identity.py` แล้วรัน test อีกครั้ง ต้อง PASS
- [ ] **Step 4:** รัน `.venv/Scripts/python tools/check_identity.py weasel` กับ fork ที่ยังไม่แก้ ผลที่คาด: exit 1 และพบทุก pattern (ยืนยันว่าตัวตรวจจับของจริงได้) บันทึกจำนวนที่พบไว้ในรายงาน
- [ ] **Step 5:** เพิ่ม job `identity` ใน `.github/workflows/ci.yml` ที่ checkout submodule แล้วรัน CLI แต่ตั้ง `continue-on-error: true` ไว้ชั่วคราวจนกว่า Task 3 จะเสร็จ
- [ ] **Step 6:** commit ข้อความ `feat(tools): legacy Weasel identity checker` และ push

---

### Task 3: เปลี่ยนตัวตนใน fork

**Files (ใน `weasel/`, branch `kaoke`):**
- Modify: `include/WeaselConstants.h`, `include/WeaselIPC.h`, `include/WeaselUtility.h`, `RimeWithWeasel/WeaselUtility.cpp`, `WeaselTSF/Globals.cpp`, `WeaselDeployer/SwitcherSettingsDialog.cpp` และทุกไฟล์ที่ `check_identity.py` รายงาน
- Modify (repo หลัก): ตัวชี้ submodule `weasel`, `.github/workflows/ci.yml` (เอา `continue-on-error` ออก)

**Interfaces:**
- Consumes: `docs/identity.md` (Task 2)
- Produces: fork ที่ `check_identity.py weasel` exit 0 (ยกเว้น pattern ภาษา ซึ่งจะผ่านใน Task 4 ให้ใช้ allowlist ชั่วคราวเฉพาะ `imesetup.cpp` และ `Globals.h`) โดยค่าทุกค่าตรงกับ Global Constraints

- [ ] **Step 1:** แทนค่าคงที่ใน `WeaselConstants.h` ด้วย `WEASEL_CODE_NAME "KaokeTyping"`, `WEASEL_REG_KEY L"Software\\KaokeTyping"`, `RIME_REG_KEY L"Software\\KaokeTyping"` และใน `WeaselIPC.h` ด้วย `WEASEL_IPC_WINDOW L"KaokeTypingIPCWindow_1.0"`, `WEASEL_IPC_PIPE_NAME L"KaokeTypingNamedPipe"`
- [ ] **Step 2:** แก้ path รีจิสทรีและ `%AppData%\\Rime` ที่เขียนตรงๆ ในโค้ด (`RimeWithWeasel/WeaselUtility.cpp:8,23`, `include/WeaselUtility.h:220`, `WeaselDeployer/SwitcherSettingsDialog.cpp:117-119` และที่ checker พบเพิ่ม) ให้ใช้ค่าคงที่จาก Step 1 และใช้ `%AppData%\\KaokeTyping`
- [ ] **Step 3:** ใส่ GUID ใหม่ 4 ตัวจาก `docs/identity.md` ใน `WeaselTSF/Globals.cpp` แล้วค้นหาชื่อ mutex หรือ window class อื่นที่ขึ้นต้นด้วย `Weasel` (`grep -rn 'L"Weasel' weasel --include=*.cpp --include=*.h`) ถ้าชื่อนั้นถูกสร้างเป็น object ระดับระบบ (mutex, event, window class, service) ให้เปลี่ยนเป็น `KaokeTyping…`
- [ ] **Step 4:** ชื่อที่แสดงใน `include/WeaselUtility.h:197-199` ทุกภาษาให้เป็น `L"Kaoke Typing"`
- [ ] **Step 4b (security review, D7):** ตรวจว่า named pipe ของ server สร้างด้วย `FILE_FLAG_FIRST_PIPE_INSTANCE` และมี security descriptor ที่ให้เฉพาะ session ของผู้ใช้คนนั้นเชื่อมต่อได้ (ดูที่ `WeaselIPCServer` ซึ่งเป็นที่สร้าง pipe) ถ้ายังไม่มี ให้เพิ่ม แล้วบันทึกสิ่งที่พบและสิ่งที่แก้ไว้ใน `docs/identity.md` หัวข้อ "IPC security"
- [ ] **Step 5:** รัน `.venv/Scripts/python tools/check_identity.py weasel` ผลที่คาด: exit 0 (โดยมี allowlist ชั่วคราวตามที่ระบุใน Interfaces)
- [ ] **Step 6:** commit ใน fork ข้อความ `kaoke: replace Weasel identity (GUIDs, registry, IPC, data dir)` แล้ว push branch `kaoke` อัปเดตตัวชี้ submodule ใน repo หลัก เอา `continue-on-error` ออกจาก job `identity` แล้ว commit ข้อความ `chore: bump weasel (identity)` และ push จากนั้นรอดูด้วย `gh run watch` ว่า job `identity` ผ่าน

---

### Task 4: ลงทะเบียนเป็นภาษาลาว

**Files (ใน `weasel/`):**
- Modify: `WeaselTSF/Globals.h`, `WeaselTSF/Register.cpp`, `WeaselSetup/imesetup.cpp`, `WeaselSetup/WeaselSetup.cpp`, `WeaselSetup/InstallOptionsDlg.*`

**Interfaces:**
- Produces: `KaokeSetup.exe /i` ลงทะเบียน TSF profile ใต้ LANGID `0x0454` และเรียก `InstallLayoutOrTip(L"0454:{<CLSID>}{<PROFILE>}", 0)` ซึ่งจะเพิ่มภาษาลาวเข้ารายการภาษาของผู้ใช้ด้วย ส่วน `/u` ยกเลิกการลงทะเบียนทั้งหมด

- [ ] **Step 1:** ใน `Globals.h` ให้กำหนด `TEXTSERVICE_LANGID` เป็น `MAKELANGID(LANG_LAO, SUBLANG_LAO_LAO)` และลบ variant ภาษาจีน (HANT, HONGKONG, MACAU, SINGAPORE) ที่ใช้ตอนลงทะเบียนออก
- [ ] **Step 2:** ใน `imesetup.cpp` ให้ทำดังนี้:
  - เอาทางเลือก `hant`/`hans` ออก ให้เหลือ profile ลาวเพียงตัวเดียว
  - เปลี่ยน `PSZTITLE_*` เป็นสตริงเดียว `0454:{CLSID}{PROFILE}` ที่สร้างจาก GUID ใน `docs/identity.md`
  - `enable_profile` ต้องใช้ `0x0454`
  - **ตัดการลงทะเบียน IME แบบเก่า (IMM32, ไฟล์ `.ime`, คีย์ `Keyboard Layouts\E020xxxx`) ออกทั้งหมด** เพราะ Windows 8.1 ขึ้นไปใช้ TSF
- [ ] **Step 3:** ตัดตัวเลือก "繁體/简体" ออกจากหน้าต่างตัวเลือกการติดตั้งของ `WeaselSetup` และในโหมดเงียบให้ใช้ค่าภาษาลาวเสมอ
- [ ] **Step 4:** เอา allowlist ชั่วคราวของ Task 3 ออก แล้วรัน `.venv/Scripts/python tools/check_identity.py weasel` ผลที่คาด: exit 0
- [ ] **Step 5:** commit ใน fork ข้อความ `kaoke: register as Lao (0x0454) TSF profile only` แล้ว push จากนั้น bump ตัวชี้ submodule commit ข้อความ `chore: bump weasel (Lao registration)` push และดูว่า `identity` ผ่าน

---

### Task 5: เตรียมข้อมูลสำหรับตัวติดตั้ง (`installer/prepare_data.py`)

**Files:**
- Create: `installer/prepare_data.py`, `installer/tests/test_prepare_data.py`

**Interfaces:**
- Consumes: `schema/*` (แผนที่ 1), `PRELUDE_SHA`, `PRELUDE_SHA256` และ URL จาก `tools/rime_eval.py` (แผนที่ 1b Task 3) ทุกไฟล์ prelude ต้องตรง `PRELUDE_SHA256` ก่อนนำไปใส่ใน `out/`
- **ปิดข้อขัดแย้งเรื่อง `default.custom.yaml` (health scan I5):** ย้าย `PRELUDE_SHA`, `PRELUDE_SHA256`, การดาวน์โหลด/ตรวจ prelude และฟังก์ชันสร้าง `default.yaml` (`make_default_yaml(prelude_text: str) -> str`) ไปไว้ใน module กลาง `tools/prelude.py` เพื่อไม่ให้ `rime_eval` กับ `prepare_data` import วนกัน (ทั้งคู่ import จาก `tools/prelude.py`) แล้วให้ `tools/rime_eval.prepare_workdir` สร้าง `default.yaml` ด้วยฟังก์ชันเดียวกับ `prepare_data` เพื่อให้เทสต์ใช้ config เดียวกับที่ตัวติดตั้งส่ง แล้วลบ `schema/default.custom.yaml` และอัปเดตหัวข้อนี้ใน `2026-12-14-plan1-followups.md` ว่า "ตัดสินแล้ว: ไม่ส่ง default.custom.yaml, ใช้ default.yaml ที่สร้างขึ้นทั้งในเทสต์และตัวติดตั้ง"
- Produces: `prepare(out: Path, schema_dir: Path, prelude_dir: Path) -> list[Path]` สร้าง `out/` ที่มี schema ทั้ง 4 ไฟล์, `default.yaml` (prelude ที่แก้ `schema_list` ให้เหลือ `[{schema: lao_karaoke}]` โดยแก้ทีละบรรทัด ห้ามโหลด YAML แล้วเขียนใหม่ทั้งไฟล์ เพื่อคงคอมเมนต์และลำดับไว้), `key_bindings.yaml`, `punctuation.yaml` ส่วน `out/licenses/` มี `LICENSE`, `LICENSES.md` และ `licenses/*` CLI `python installer/prepare_data.py --out installer/build/data` จะดาวน์โหลด prelude ที่ SHA ที่ pin ไว้

- [ ] **Step 1: เขียน test ที่ fail**

```python
def test_prepare_copies_required_files(tmp_path):   # ตรวจครบทุกไฟล์ใน Global Constraints
def test_default_yaml_schema_list_only_lao(tmp_path):
    # ใช้ default.yaml จำลองที่มี schema_list: [luna_pinyin, cangjie5] → ต้องเหลือแค่ [{schema: lao_karaoke}]
    # และคอมเมนต์อื่นในไฟล์ยังอยู่
def test_never_ships_default_custom_yaml(tmp_path): # schema/default.custom.yaml ห้ามอยู่ใน out/
def test_prelude_sha_matches_rime_eval():           # prepare_data ใช้ PRELUDE_SHA ตัวเดียวกับ tools/rime_eval.py
def test_rejects_tampered_prelude(tmp_path):        # prelude ที่ hash ไม่ตรง PRELUDE_SHA256 → RuntimeError, out/ ไม่มีไฟล์นั้น
def test_rime_eval_uses_generated_default_yaml(tmp_path):  # prepare_workdir ได้ default.yaml แบบเดียวกับ prepare()
```

- [ ] **Step 2:** รัน `.venv/Scripts/python -m pytest installer/tests -v` ต้อง FAIL แล้วเขียน `prepare_data.py` จากนั้นรันอีกครั้ง ต้อง PASS
- [ ] **Step 3:** รัน `.venv/Scripts/python installer/prepare_data.py --out installer/build/data` แล้วใช้ `rime_deployer.exe --build` จาก `librime/dist/bin` กับโฟลเดอร์นั้น เพื่อยืนยันว่า RIME compile ได้ ผลที่คาด: ได้ `build/lao_karaoke.table.bin` และ `build/lao_karaoke_abbrev.table.bin`
- [ ] **Step 4:** เพิ่ม `installer/build/` ใน `.gitignore` แล้ว commit ข้อความ `feat(installer): prepare RIME data for packaging`

---

### Task 6: แบรนด์ ไอคอน และสคริปต์ NSIS (`installer/kaoke.nsi`)

**Files:**
- Create: `tools/make_icons.py`, `installer/icons/kaoke.ico`, `installer/kaoke.nsi`
- Modify (ใน `weasel/`): ไฟล์ `.rc` ของ WeaselServer, WeaselSetup, WeaselDeployer และ WeaselTSF (ProductName, FileDescription, CompanyName = "Kaoke Typing project"), `resource/*.ico`, URL appcast ของ WinSparkle (ให้ชี้ไปที่ `https://github.com/panngeun6531/kaoke-typing/releases/latest/download/appcast.xml`) และให้ค่าเริ่มต้นของภาษา UI เป็นภาษาอังกฤษ

**Interfaces:**
- Produces: `makensis /DPRODUCT_VERSION=<v> installer/kaoke.nsi` ได้ไฟล์ `installer/archives/kaoke-typing-<v>-installer.exe`

**สิ่งที่ `kaoke.nsi` ต้องมี (ดัดแปลงจาก `weasel/output/install.nsi`):**
- `Name "Kaoke Typing ${PRODUCT_VERSION}"`, `InstallDir` และ uninstall key ตาม Global Constraints, `RequestExecutionLevel admin`, ใช้ไอคอน `installer/icons/kaoke.ico`
- ไฟล์ที่ติดตั้ง: ไบนารีของ Weasel fork (`kaoke.dll`, `kaokex64.dll`, `kaokeARM64X.dll`, `KaokeServer.exe`, `KaokeDeployer.exe`, `KaokeSetup.exe`, `rime.dll`, `WinSparkle.dll`, `start_service.bat`, `stop_service.bat`) และ `installer/build/data/*` ไปที่ `$INSTDIR\data`
- **ห้ามมี** `DeleteRegKey HKLM SOFTWARE\Rime` และห้ามแตะ path ของ Weasel ใดๆ ห้ามติดตั้ง plum, rime-install, curl หรือ 7z
- ลำดับการติดตั้ง: หยุด service เดิม (ถ้ามี, เพื่อรองรับการอัปเกรด) → คัดลอกไฟล์ → `KaokeSetup.exe /i` → `KaokeDeployer.exe /deploy` → เริ่ม service
- ตอนอัปเกรด ห้ามลบ `%AppData%\KaokeTyping`
- ตัวถอนการติดตั้ง: หยุด service → `KaokeSetup.exe /u` → ลบ `$INSTDIR` และรีจิสทรี `Software\KaokeTyping` และ uninstall key **แต่เก็บ `%AppData%\KaokeTyping` ไว้** (ข้อมูลที่ระบบเรียนรู้เป็นของผู้ใช้)
- `/S` ต้องทำงานครบโดยไม่มีหน้าต่าง
- **ไม่มีหน้าเลือกโฟลเดอร์ และ `.onInit` ตั้ง `$INSTDIR` เป็นค่าตาม Global Constraints เสมอ** แม้จะส่ง `/D=` มา (D3)
- WinSparkle: ฝัง public key EdDSA ใน `.rc` ของ WeaselServer (resource `EdDSAPub`) และตั้งค่าเริ่มต้นให้ automatic check ปิด (D1) ส่วน public key ให้รับจากผู้ใช้ ดู Task 7 Step 5

- [ ] **Step 1:** เขียน `make_icons.py` ให้ดาวน์โหลด Noto Sans Lao (OFL, จาก `notofonts/lao` release) แล้ววาด "ກ" สีขาวบนพื้นสีน้ำเงิน `#1E5AA8` (มุมโค้ง) และ export ICO ขนาด 16/20/24/32/48/256 (ต้องเพิ่ม `pillow` ใน extras `test`) จากนั้นบันทึกสัญญาอนุญาต OFL ของฟอนต์ไว้ใน `installer/icons/LICENSE-font.txt`
- [ ] **Step 2a:** อัปเกรด WinSparkle ใน fork จาก 0.6.0 เป็นรุ่น 0.9.x ล่าสุด (header `include/winsparkle*.h`, `lib/` และ `lib64/` `WinSparkle.lib`, DLL ของ x86/x64/ARM64) ดาวน์โหลดจาก GitHub Releases ของ `vslavik/winsparkle` และ pin SHA-256 ของไฟล์ zip ที่ใช้ แล้วเพิ่ม `tools/check_winsparkle.py` (มีเทสต์) ที่อ่าน `include/winsparkle-version.h` แล้ว exit 1 ถ้าเวอร์ชัน < 0.9 หรือ `WeaselServer/WeaselServer.rc` ไม่มี `EdDSAPub EDDSA` และเพิ่ม CLI นี้ใน job `identity` ของ CI
- [ ] **Step 2:** แก้ `.rc`, ไอคอน, appcast และภาษา UI ใน fork แล้ว commit ข้อความ `kaoke: branding and update feed` และ push
- [ ] **Step 3:** เขียน `kaoke.nsi` ตามข้อกำหนดข้างบน
- [ ] **Step 4:** รัน `.venv/Scripts/python tools/check_identity.py weasel installer` ผลที่คาด: exit 0
- [ ] **Step 5:** commit ข้อความ `feat(installer): Kaoke Typing NSIS installer and icons` (bump submodule ด้วย) แล้ว push

---

### Task 7: CI สร้างตัวติดตั้ง และทดสอบด้วยมือ

**Files:**
- Create: `.github/workflows/build-installer.yml`, `docs/testing/manual-install-test.md`, `docs/release/signpath.md`

**Interfaces:**
- Consumes: ทุก Task ก่อนหน้า
- Produces: artifact `kaoke-typing-installer` ทุกครั้งที่ push และ GitHub Release (ที่มีตัวติดตั้งและ `appcast.xml`) เมื่อ push แท็ก `v*`

- [ ] **Step 1:** เขียน `build-installer.yml` (runner `windows-2022`) ขั้นตอน:
  1. checkout พร้อม submodules
  2. cache และติดตั้ง boost 1.84.0 ตามแบบ `weasel/.github/workflows/release-ci.yml`
  3. `weasel/get-rime.ps1`
  4. `setup-msbuild`
  5. คัดลอก `env.vs2022.bat` → `env.bat`
  6. `build.bat` สำหรับ x86, x64 และ ARM64
  7. `python installer/prepare_data.py --out installer/build/data`
  8. `tools/check_identity.py`
  9. ติดตั้ง NSIS
  10. `makensis`
  11. upload artifact
  12. ถ้าเป็นแท็ก ให้สร้าง Release พร้อม `appcast.xml`

  ตั้ง `permissions: contents: write` เฉพาะ job ที่สร้าง release ส่วน job อื่นเป็น `read`

  **แยกเป็น 2 job (D2):**
  - `build`: ทำข้อ 1–11 ด้วยสิทธิ์ `contents: read` เท่านั้น
  - `release`: `needs: build` ทำงานเฉพาะแท็ก `v*` ใช้ `environment: release` (ต้องมีผู้อนุมัติ) และ `contents: write` ถ้าใช้ `actions/checkout` ใน job นี้ต้องตั้ง `persist-credentials: false` ขั้นตอนมีแค่ดาวน์โหลด artifact, ตรวจ SHA-256 ของ artifact ที่ build job เขียนไว้, เซ็น EdDSA ด้วย `WINSPARKLE_EDDSA_PRIVATE_KEY`, สร้าง `appcast.xml` ที่มี `sparkle:edSignature`, แล้ว publish
  - action ทุกตัวต้อง pin ด้วย commit SHA และ boost/NSIS ต้องตรวจ SHA-256 ก่อนใช้
- [ ] **Step 2:** push แล้วดูด้วย `gh run watch` จนกว่าจะเขียว แก้ทีละจุดที่ fail และ commit แต่ละการแก้แยกกัน
- [ ] **Step 3:** ดาวน์โหลด artifact ด้วย `gh run download` แล้วตรวจขนาดไฟล์ ใช้ `7z l` ดูรายการไฟล์ใน installer เทียบกับ Global Constraints ว่าไม่มีไฟล์ที่ห้ามรวม
- [ ] **Step 4:** เขียน `docs/testing/manual-install-test.md` (ภาษาไทย) เป็นรายการตรวจที่ทำบน Windows 10 และ 11 ครอบคลุม Review Focus ทั้ง 5 ข้อ:
  - ติดตั้งปกติและแบบ `/S`
  - Win+Space แล้วเห็น "Kaoke Typing" ใต้ ລາວ
  - พิมพ์ `sabaidi` ใน Notepad, Chrome, Word และแอป Store (เช่น Sticky Notes)
  - ติดตั้งคู่กับ Weasel ตัวจริง
  - อัปเกรดทับเวอร์ชันเก่าแล้วคำที่เรียนรู้ยังอยู่
  - ถอนการติดตั้งขณะใช้งาน แล้วตรวจว่าไม่มี service หรือรายการในภาษาลาวค้าง
  - คำเตือน SmartScreen และวิธีกด "More info → Run anyway"
- [ ] **Step 5:** เขียน `docs/release/signpath.md` ระบุขั้นตอนที่เจ้าของโปรเจกต์ต้องทำเอง: สมัคร SignPath Foundation (open-source) ด้วย repo `kaoke-typing` และจุดที่จะเพิ่มขั้นตอนเซ็นใน `build-installer.yml` เมื่อได้รับอนุมัติ และเขียน `docs/release/update-signing.md` (ภาษาไทย) ซึ่งเป็นขั้นตอนที่ผู้ใช้ทำเองบนเครื่องตัวเอง ห้ามให้ subagent สร้างหรือเห็น private key:
  - สร้างคู่กุญแจ EdDSA ด้วย `winsparkle-tool generate-key`
  - สร้าง environment `release` ที่มี required reviewer
  - ใส่ private key เป็น secret
  - ส่ง public key ให้ controller ใส่ใน `.rc`
  - จนกว่าผู้ใช้จะทำขั้นตอนนี้เสร็จ job `release` ต้อง fail ทันทีถ้าไม่มี secret และห้ามปล่อย release ที่ไม่มีลายเซ็น
- [ ] **Step 6:** commit ข้อความ `ci: build Kaoke Typing installer` และ push
- [ ] **Step 7 (ผู้ใช้หรือ controller ที่ได้รับอนุญาต):** ทำตาม `manual-install-test.md` บนเครื่องจริง แล้วบันทึกผลกลับใน PR การติดตั้ง IME บนเครื่องนี้ต้องขออนุญาตผู้ใช้ก่อน

---

### Task 8: ปิดช่องโหว่ของ named pipe (ต้องเสร็จก่อนปล่อยเวอร์ชันใดๆ ให้ผู้ใช้)

**ที่มา:** review ของ Task 3 (2026-12-15) ยืนยันว่า pipe ของ Weasel ต้นฉบับใช้ DACL `D:(A;;FA;;;SY)(A;;FA;;;WD)(A;;FA;;;AC)` (Everyone เข้าได้เต็ม), handle สืบทอดได้, ไม่มี `FILE_FLAG_FIRST_PIPE_INSTANCE` และไม่มี `PIPE_REJECT_REMOTE_CLIENTS` และชื่อ pipe มีแค่ชื่อผู้ใช้ บนเครื่องที่มีหลาย session (สลับผู้ใช้, RDP, terminal server) บัญชีอื่นจึงสร้าง instance ของ pipe เดียวกันแล้วรับข้อความที่ผู้ใช้พิมพ์ได้ ซึ่งขัดกับ anti-goal "ข้อความที่พิมพ์ต้องไม่ออกจากเครื่อง/ไม่ไปถึงคนอื่น" รายละเอียดอยู่ใน `docs/identity.md` หัวข้อ "IPC security"

**Files (ใน `weasel/`):** `WeaselIPCServer/SecurityAttribute.cpp`, `WeaselIPC/PipeChannel.cpp` (และ header ที่เกี่ยวข้อง)

**ข้อบังคับ:**
- DACL สร้างตอนรันเป็น `S:(ML;;NW;;;LW)D:(A;;FA;;;SY)(A;;FA;;;<SID ของผู้ใช้>)(A;;FA;;;AC)` (SID จาก `OpenProcessToken` → `GetTokenInformation(TokenUser)` → `ConvertSidToStringSidW`) และ `bInheritHandle = FALSE`
- เพิ่ม `PIPE_REJECT_REMOTE_CLIENTS` ใน pipe mode
- `CreateNamedPipe` ครั้งแรกของ server ใช้ `FILE_FLAG_FIRST_PIPE_INSTANCE` และถ้าได้ `ERROR_ACCESS_DENIED` ให้หยุด (ไม่วน retry)
- ฝั่ง client หลัง `CreateFile` ตรวจว่า server เป็นผู้ใช้คนเดียวกัน (`GetNamedPipeServerProcessId` → token user SID เทียบกับของ client) ถ้าไม่ตรงให้ตัดการเชื่อมต่อ
- ชื่อ pipe สร้างจาก SID แทนชื่อผู้ใช้ (ถ้าไม่กระทบ client รุ่นเก่าเพราะ Kaoke ยังไม่เคยปล่อย)

**การทดสอบ:** build ผ่านใน CI ของ Task 7, แล้วทดสอบด้วยมือตาม `docs/testing/manual-install-test.md` (เพิ่มหัวข้อ "แอป UWP/Store ยังพิมพ์ได้" และ "บัญชีที่สองบนเครื่องเดียวกันเชื่อมต่อ pipe ไม่ได้")

- [ ] **Step 1:** แก้ตามข้อบังคับ commit ใน fork `kaoke: harden IPC pipe (owner-only DACL, first instance, reject remote)` แล้ว push
- [ ] **Step 2:** bump submodule, push, ให้ `build-installer.yml` build ผ่าน
- [ ] **Step 3:** เพิ่มหัวข้อทดสอบใน `manual-install-test.md` และ `docs/identity.md` บันทึกว่าแก้แล้ว
- [ ] **Step 4:** ห้ามสร้างแท็ก `v*` หรือ Release ใดๆ ก่อน Task 8 เสร็จ (ใส่เงื่อนไขนี้ใน `docs/release/` ด้วย)

