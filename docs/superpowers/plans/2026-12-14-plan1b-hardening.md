# แผนที่ 1b: แก้ตามผลสแกน health และ security ก่อนเริ่มแผนที่ 2 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** แก้ปัญหาที่สแกนพบในงานของแผนที่ 1 (romanization ไม่ครอบคลุม, โค้ดเปราะ, supply chain ของ CI) ให้เสร็จก่อนเริ่มแผนที่ 2

**Architecture:** ไม่มีส่วนประกอบใหม่ แก้ใน `dict-builder/`, `schema/`, `tools/` และ `.github/workflows/ci.yml` ที่มีอยู่แล้ว แบ่งเป็น 3 task ที่แยกไฟล์กันชัดเจน

**Tech Stack:** Python 3.13, pytest, RIME YAML, PowerShell, GitHub Actions

**Spec:** [docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md](../specs/2026-12-14-lao-karaoke-ime-design.md)
**ที่มาของงาน:** รายงาน health scan และ security review วันที่ 2026-12-14 (สรุปไว้ในแต่ละ task)

## Global Constraints

- ข้อความที่ผู้ใช้พิมพ์ต้องไม่ออกจากเครื่อง โค้ดของเส้นทางพิมพ์ต้องไม่มีการเรียกเครือข่าย
- ผล golden ของแถว `seed` ทั้งหมดใน `tests/golden.tsv` ต้องยังได้ top-1 ครบ 100% หลังแก้ทุก task
- `schema/lao_karaoke.dict.yaml` ที่ commit ต้องตรงกับผลของ `python -m kaoke_dict.build_dict --out ... --version <version ใน header>` ทุกไบต์ (CI ตรวจ) ถ้าเปลี่ยนตัวสร้าง dict ต้อง rebuild แล้ว commit ใหม่ โดยใช้ version `2026.12.14` เดิม
- ทุกโค้ดใหม่ต้องมีเทสต์ เทสต์ที่ใช้ rime.dll ติด marker `rime` ตามแบบที่มีอยู่
- ห้ามเพิ่ม dependency ใหม่ใน `dict-builder/pyproject.toml`

## Review Focus

1. **คำที่พิมพ์แบบ `u` แทนสระ ັ** (`huk`, `muk`, `khup`) ต้องได้คำลาวที่ถูกต้องเป็นอันดับแรก และคำที่เคยได้อันดับแรกในแถว seed ต้องไม่หลุด (Task 1)
2. **คำที่มี ຣ เป็นพยัญชนะควบ** (ພຣະ, ຝຣັ່ງ, ໂປຣແກຣມ) ต้องอยู่ในพจนานุกรม และพิมพ์ได้ทั้งแบบมี `r` และไม่มี `r` (Task 1)
3. **ไฟล์ TSV ที่ผู้ช่วยแก้ใน Excel** ซึ่งมีแถวเสีย ตัวอักษร ໆ หรือไม่มี header ต้องได้ข้อความ error ที่บอกไฟล์และแถว ห้ามข้ามแถวเงียบ ๆ (Task 1, Task 2)
4. **ไฟล์ที่ดาวน์โหลดถูกแก้หรือเสียระหว่างทาง** (librime, prelude) ต้องทำให้ CI ล้ม ห้ามใช้ไฟล์นั้นต่อ (Task 3)
5. **`--work` ที่ชี้ผิดที่** ต้องไม่ลบโฟลเดอร์ของผู้ใช้ (Task 2)

---

### Task 1: ครอบคลุม romanization (ັ→u, ຣ ควบ, ໆ) และรายงานคำที่ถูกข้าม

**Files:**
- Modify: `schema/lao_karaoke.schema.yaml` (speller.algebra)
- Modify: `dict-builder/src/kaoke_dict/lao_text.py`, `dict-builder/src/kaoke_dict/romanize.py`, `dict-builder/src/kaoke_dict/tsv_files.py`, `dict-builder/src/kaoke_dict/build_dict.py`
- Modify: `schema/lao_karaoke.dict.yaml` (rebuild), `tests/golden.tsv`, `docs/helpers/open-items.md`
- Test: `dict-builder/tests/test_romanize.py`, `dict-builder/tests/test_lao_text.py`, `dict-builder/tests/test_tsv_files.py`, `dict-builder/tests/test_build_dict.py`, `tools/tests/` (เทสต์ rime)

**Interfaces:**
- Consumes: `romanize_word(word) -> str`, `syllables(word) -> list[str]`, `build_entries(...)`, `load_boost`, `load_overrides`, `TsvError`
- Produces: `build_dict.main()` เขียนรายการคำที่ถูกข้ามและมี count ≥ 50 ลง stderr ในรูปแบบ `skipped (count>=50): <word>\t<count>` หนึ่งบรรทัดต่อคำ แล้วต่อด้วยบรรทัดสรุป `skipped: <N> words`

- [ ] **Step 1: เขียนเทสต์ที่ล้มก่อน**
  - romanize: `romanize_word("ພຣະ") == "phra"`, `romanize_word("ຝຣັ່ງ") == "frang"`, `romanize_word("ໂປຣແກຣມ") == "pro kraem"`, `romanize_word("ຄຣິສ") == "khris"` ถ้า syllable ของคำใดแยกต่างจากนี้ ให้แก้ค่าที่คาดหวังตามหลักต่อไปนี้ แล้วบันทึกเหตุผลในรายงาน: พยัญชนะต้น + ຣ ให้รหัสเป็น initial ของตัวแรกต่อด้วย `r` (ກຣ→kr, ຂຣ/ຄຣ→khr, ຕຣ→tr, ທຣ→thr, ປຣ→pr, ພຣ→phr, ຟຣ/ຝຣ→fr, ບຣ→br, ດຣ→dr, ສຣ→sr) พยัญชนะ ຣ ตัวเดียวเป็นต้นพยางค์ยังเป็น `l` เหมือนเดิม
  - lao_text: `syllables("ພຣະເຈົ້າ") == ["ພຣະ", "ເຈົ້າ"]` และ `syllables("ໂປຣແກຣມ") == ["ໂປຣ", "ແກຣມ"]`
  - tsv_files: แถว boost หรือ override ที่มีอักขระที่ไม่ใช่อักขระของพยางค์ลาว (เช่น ໆ U+0EC6, ຯ, เลขลาว ໐-໙) ต้องได้ `TsvError` ที่ระบุชื่อไฟล์และเลขแถว
  - build_dict: `main()` กับ count ปลอมที่มีคำถูกข้าม 1 คำ count 60 และ 1 คำ count 10 ต้องเขียน stderr ตาม Produces โดยมีเฉพาะคำ count 60 ในรายการ
  - rime (marker `rime`): `menu("huk")[0] == "ຮັກ"`, `menu("khoihukjao")[0] == "ຂ້ອຍຮັກເຈົ້າ"`, `"ພຣະ"` อยู่ใน `menu("phra")` และ `"ພຣະ"` อยู่ใน `menu("pha")`

- [ ] **Step 2: รันเทสต์ให้เห็นว่าล้ม**
  Run: `.venv\Scripts\python.exe -m pytest dict-builder/tests tools/tests -q`
  Expected: เทสต์ใหม่ล้ม ส่วนเทสต์เดิมผ่าน

- [ ] **Step 3: แก้โค้ด**
  - lao_text/romanize: รองรับพยัญชนะ + ຣ เป็นพยัญชนะต้นควบ (ตามตารางใน Step 1) ทั้งในตัวแยกพยางค์และในตัวแปลงรหัส
  - schema algebra เพิ่ม 2 กฎ: `derive/^([a-z]+)r/$1/` (พิมพ์ไม่ใส่ r ได้, ต้องไม่กระทบ ຣ ตัวเดียวซึ่งเป็น `l`) และกฎที่ให้ `a` ในพยางค์ปิด (ลงท้าย k, p, t, n, m, ng) พิมพ์เป็น `u` ได้ เช่น `derive/a(k|p|t|n|m|ng)$/u$1/` วางกฎนี้**ก่อน** `derive/a/aa/` และต้องดูผลกับแถว seed ทุกแถว
  - tsv_files: `_is_lao` ตรวจกับชุดอักขระของพยางค์ลาว (`SYLLABLE_CHARS` หรือชุดที่ `lao_text` ใช้) แทนช่วง U+0E80–U+0EFF ทั้งหมด
  - build_dict: เขียนรายการคำที่ถูกข้ามตาม Produces
  - rebuild `schema/lao_karaoke.dict.yaml` ด้วย version `2026.12.14`

- [ ] **Step 4: อัปเดต golden และ open-items**
  - `tests/golden.tsv` เพิ่มแถว seed: `huk	ຮັກ`, `khoihukjao	ຂ້ອຍຮັກເຈົ້າ`, `phra	ພຣະ` (ถ้า `phra` ไม่ได้ ພຣະ เป็นอันดับแรก ให้ใส่แถวนี้เฉพาะเมื่อแก้ได้ ไม่ใช่ลดเกณฑ์)
  - `docs/helpers/open-items.md` ข้อ 1 และ 2 เปลี่ยนเป็น "แก้แล้วด้วยค่าเริ่มต้น (ผู้ช่วยยืนยันหรือแก้ผ่าน overrides.tsv)" และเพิ่มข้อใหม่: ຫຼາຍໆ / คำที่มี ໆ ยังไม่รองรับ ต้องให้ผู้ช่วยบอกว่าพิมพ์อย่างไร

- [ ] **Step 5: รันทั้งชุดและ golden**
  Run: `.venv\Scripts\python.exe -m pytest dict-builder/tests tools/tests -q` และ `.venv\Scripts\python.exe tools/rime_eval.py --rime-dir librime --golden tests/golden.tsv`
  Expected: ผ่านทั้งหมด, `seed: top-1 1.000`, จำนวนคำที่ถูกข้ามลดลงจาก 2,449 (รายงานตัวเลขใหม่)

- [ ] **Step 6: Commit** `feat(dict): support r-clusters and u-for-short-a spellings`

### Task 2: ความทนทานของโค้ด

**Files:**
- Modify: `dict-builder/src/kaoke_dict/lao_text.py`, `romanize.py`, `tsv_files.py`, `build_dict.py`, `fetch_sources.py`, `tools/rime_eval.py`, `.gitignore`
- Create: `tools/try_typing.py`
- Test: ไฟล์เทสต์ที่ตรงกับแต่ละโมดูลใน `dict-builder/tests/` และ `tools/tests/`

**Interfaces:**
- Consumes: ฟังก์ชันเดิมทั้งหมด ห้ามเปลี่ยน signature สาธารณะ
- Produces: `tools/try_typing.py [words...]` แสดงรายการคำลาวของแต่ละ input และถ้าไม่มี argument จะเปิดโหมดโต้ตอบ

- [ ] **Step 1: เขียนเทสต์ที่ล้มก่อน แล้วแก้ทีละข้อ**
  1. `romanize_word("ແກວງ" * 2000)` ต้อง raise `UnsupportedLao` ไม่ใช่ `RecursionError` (แก้ที่ `_is_medial_wo`/`_core` ให้ไม่ recurse ไม่จำกัด และให้ `romanize_word` แปลง `RecursionError` เป็น `UnsupportedLao`)
  2. `load_counts`: แถวที่ count ไม่ใช่ตัวเลขต้องได้ `ValueError` ที่มีชื่อไฟล์และเลขแถว, header ต้องเป็น `word	count` ไม่อย่างนั้น error, อ่านด้วย `csv.QUOTE_NONE` (คำที่ขึ้นต้นด้วย `"` ต้องไม่กลืน tab)
  3. `_DICT_CODE_RE` ใช้ `fullmatch` แทน `match` (`"sa bai\n"` ต้องไม่ผ่าน)
  4. `assert set(FINAL_CODES) == FINALS` เปลี่ยนเป็นเงื่อนไขที่ raise `RuntimeError` ตอน import
  5. `tsv_files._rows`: ไฟล์ที่ว่างหรือไม่มี header ต้องได้ `TsvError`
  6. `fetch_sources.download`: ห้าม retry เมื่อได้ HTTP 4xx, ลบไฟล์ `.part` เมื่อล้ม, `parse_csv_column` ต้อง raise เมื่อไม่มีคอลัมน์ที่ขอ, `_REF_RE` ต้องไม่จับ `<references>`
  7. `rime_eval --work`: ปฏิเสธ (exit 2 พร้อมข้อความ) ถ้า path ที่ resolve แล้วเป็น repo root, เป็น ancestor ของ repo root หรือของ `--schema-dir`, หรือเป็นโฟลเดอร์ที่มีอยู่แล้วแต่ไม่มีไฟล์ marker `.rime-eval-work` (ให้ `prepare_workdir` เขียน marker นี้ทุกครั้ง)
  8. `.gitignore` เพิ่ม `*.part`, `.coverage`, `.ruff_cache/`
- [ ] **Step 2: เพิ่ม `tools/try_typing.py`** ใช้ `prepare_workdir(REPO / "schema", REPO / "rime-work" / "try")` และ `RimeSession(REPO / "librime", work)` แสดงผลเป็น `1.<คำ>  2.<คำ> ...` และเพิ่มวิธีใช้ 3 บรรทัดใน `README.md` เทสต์ (marker `rime`): รัน `main(["sabaidi"])` แล้ว stdout มี `1.ສະບາຍດີ`
- [ ] **Step 3: รันทั้งชุด** `.venv\Scripts\python.exe -m pytest dict-builder/tests tools/tests -q` ต้องผ่านทั้งหมด ถ้ามีการเปลี่ยนที่กระทบ dict ต้อง rebuild และ diff ต้องว่าง
- [ ] **Step 4: Commit** `fix: harden parsers, downloads and eval work dir`

### Task 3: Supply chain และ CI

**Files:**
- Modify: `tools/get_librime.ps1`, `tools/rime_eval.py`, `.github/workflows/ci.yml`
- Test: `tools/tests/test_rime_eval.py`

**Interfaces:**
- Consumes: `prepare_workdir`, `_fetch_prelude`, `main` ใน `tools/rime_eval.py`
- Produces: `PRELUDE_SHA256: dict[str, str]` ใน `tools/rime_eval.py` (ชื่อไฟล์ → SHA-256 hex) ซึ่งแผนที่ 2 Task 5 (`installer/prepare_data.py`) จะ import ไปใช้ตรวจไฟล์ prelude ที่ใส่ในตัวติดตั้ง

- [ ] **Step 1: prelude ต้องตรวจ SHA-256**
  - คำนวณ SHA-256 ของ 3 ไฟล์ที่ commit `PRELUDE_SHA` แล้วใส่ใน `PRELUDE_SHA256`
  - `_fetch_prelude` ตรวจ hash ทั้งไฟล์ใน cache และไฟล์ที่ดาวน์โหลดใหม่ ถ้าไม่ตรงให้ลบไฟล์ cache แล้ว raise `RuntimeError` ที่บอกชื่อไฟล์ hash ที่คาดหวัง และ hash ที่ได้
  - เทสต์: ใส่ไฟล์ cache ปลอมแล้วต้อง raise, ไฟล์ cache ที่ถูกต้องต้องผ่านโดยไม่เรียกเครือข่าย (monkeypatch `urllib.request.urlopen` ให้ล้มถ้าถูกเรียก)
- [ ] **Step 2: librime ต้องตรวจ SHA-256** `get_librime.ps1` pin ชื่อ asset และ SHA-256 ของ asset สำหรับ 1.13.1 (ดาวน์โหลดหนึ่งครั้งเพื่อคำนวณ hash แล้วเขียนค่าตายตัวลงสคริปต์) ถ้า hash ไม่ตรงให้ลบไฟล์แล้ว `throw` และถ้าส่ง `-Version` อื่นที่ไม่มี hash ให้ throw ว่าต้องเพิ่ม hash ก่อน
- [ ] **Step 3: ci.yml**
  - `permissions: contents: read` ระดับ workflow
  - `on: push: branches: [main]` และ `pull_request:` (เลิกรันซ้ำ)
  - pin `actions/checkout`, `actions/setup-python`, `actions/cache` เป็น commit SHA ของแท็กที่ใช้อยู่ (ใส่ชื่อแท็กเป็นคอมเมนต์ท้ายบรรทัด) หา SHA ด้วย `gh api repos/actions/<name>/git/ref/tags/<tag>`
  - cache `rime-work/_cache` (key จาก `hashFiles('tools/rime_eval.py')`)
  - key ของ cache librime ใช้ `hashFiles('tools/get_librime.ps1')` เหมือนเดิม (hash ของ asset อยู่ในสคริปต์แล้ว)
  - ขั้น golden: ให้ `rime_eval.py` บังคับ `--min-top1` กับแถว `seed` ด้วยเสมอ (ไม่ต้องรอ 200 แถว) และเมื่อแถว helper < 200 ให้พิมพ์ `::warning::helper rows: <n> (< 200); release gate not enforced`
  - เทสต์: `main()` คืน 1 เมื่อแถว seed ต่ำกว่าเกณฑ์ (ใช้ golden ปลอมที่ expected ผิด, marker `rime`)
- [ ] **Step 4: รันทั้งชุด** และยืนยันว่า YAML ของ `ci.yml` parse ได้ (`python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"`)
- [ ] **Step 5: Commit** `ci: verify downloads, pin actions, enforce seed gate`
