# แผนที่ 1: คลังคำลาว + RIME Schema — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้าง RIME schema `lao_karaoke` ที่เมื่อพิมพ์คาราโอเกะ (เช่น `sabaidi`) แล้วได้คำลาว (ສະບາຍດີ) เป็นตัวเลือกที่ 1 พร้อมเครื่องมือ Python ที่ใช้สร้างคลังคำ และชุดทดสอบอัตโนมัติที่วัดความแม่นยำจากตัวอย่างของคนลาว

**Architecture:** Python package `kaoke_dict` ตัดคำลาวเป็นพยางค์ แปลงแต่ละพยางค์เป็นรหัสคาราโอเกะหลัก แล้วนับความถี่จากคลังข้อความเปิด ผลลัพธ์คือไฟล์ `lao_karaoke.dict.yaml` ส่วนคำสะกดแบบอื่นๆ (`ny`→`y`/`gn`, `p`→`b`) จัดการด้วย `speller/algebra` ใน schema การทดสอบใช้ `rime_api_console` ของ librime จริง

**Tech Stack:** Python 3.13 + pytest, RIME (librime 1.13.x) schema/dict YAML, GitHub Actions (windows-latest)

**Spec:** [docs/superpowers/specs/2026-12-14-lao-karaoke-ime-design.md](../specs/2026-12-14-lao-karaoke-ime-design.md)

**แผนถัดไป (เขียนหลังแผนนี้เสร็จ):**
- แผนที่ 2: Fork Weasel → เปลี่ยนแบรนด์เป็น "Kaoke Typing", ลงทะเบียนภาษา lo-LA, ตัวติดตั้ง NSIS, ตั้งค่า WinSparkle ให้ดู GitHub Releases, CI สร้าง installer, สมัคร SignPath
- แผนที่ 3: Kaoke Settings (C# WPF, .NET Framework 4.8)

## Global Constraints

- ห้ามใช้ข้อมูล คลังคำ หรือแบรนด์ของ kalaoke.app ในทุกไฟล์
- ทุกแหล่งข้อมูลต้องใช้สัญญาอนุญาตที่เข้ากับ GPL-3 ได้ (GPL, LGPL, MIT, BSD, Apache-2.0, CC0, CC BY, CC BY-SA 4.0) และบันทึกไว้ใน `dict-builder/sources/LICENSES.md`
- รหัส (code) ในไฟล์ dict ใช้ตัวพิมพ์เล็ก a–z เท่านั้น และเว้นวรรคหนึ่งช่องระหว่างพยางค์ โดยไม่มีวรรณยุกต์
- ข้อความลาวที่ออกจากระบบต้องเป็นรูปปัจจุบัน: ໜ ໝ ຫຼ ຳ (ไม่ใช่ ຫນ ຫມ ຫລ ໍາ)
- schema ต้องไม่ import ไฟล์ punctuation ของ RIME ซึ่งให้เครื่องหมายวรรคตอนแบบจีน เครื่องหมายวรรคตอนและตัวเลขต้องเป็น ASCII
- แสดงหน้าละ 9 คำ, Space เลือกคำแรก, 1–9 เลือกตามลำดับ, `-`/`=` เปลี่ยนหน้า, Enter พิมพ์อักษรอังกฤษตามที่พิมพ์, Shift สลับลาว/อังกฤษ, `'` แยกพยางค์เอง
- เปิด `enable_user_dict: true` และ `enable_sentence: true`
- เกณฑ์ผ่าน: คำใน `tests/golden.tsv` ที่มาจากผู้ช่วยลาวต้องขึ้นเป็นตัวเลือกที่ 1 ได้ ≥ 90% โดยวัดตอน user dictionary ว่าง
- ไฟล์ข้อความทั้งหมดเป็น UTF-8 (ไม่มี BOM) และขึ้นบรรทัดใหม่ด้วย LF

## Review Focus

1. **การสะกดแบบเก่าในคลังข้อความ** (ຫນ/ໜ, ຫມ/ໝ, ຫລ/ຫຼ, ໍ+າ/ຳ): ต้องนับเป็นคำเดียวกัน และแสดงผลเป็นรูปปัจจุบัน ทดสอบใน Task 2
2. **ข้อความปนภาษาอื่น** (ละติน ตัวเลข ไทย ເລກລາວ ໆ ຯ zero-width space): ต้องถือเป็นตัวคั่น และไม่ทำให้โปรแกรมล่ม ทดสอบใน Task 2
3. **คำที่แปลงเป็นอักษรโรมันไม่ได้** (พยัญชนะบาลี ຆ ຌ, วรรณยุกต์ลอย): ให้ข้ามคำนั้น นับจำนวนคำที่ข้าม แล้ว build ต่อได้ ทดสอบใน Task 3 และ Task 5
4. **พิมพ์ติดกันโดยไม่แยกพยางค์** (`khoihakjao`, `kinkhao`) และการใช้ `'` แยกเอง (`kin'khao`): ต้องได้ทั้งวลีเป็นตัวเลือกที่ 1 ทดสอบใน Task 7
5. **กดตัวเลขหรือ Enter ระหว่างพิมพ์:** `sabai` ตามด้วย `2` ต้องได้คำที่ 2 และ Enter ต้องพิมพ์ `sabai` เป็นอักษรอังกฤษ ทดสอบใน Task 7

---

## โครงสร้างไฟล์

```text
.gitignore  LICENSE (GPL-3.0)  README.md
tests/golden.tsv                         # ตัวอย่างการพิมพ์จริง (ผู้ช่วยลาวกรอก)
docs/helpers/golden-guide.md             # วิธีกรอกสำหรับผู้ช่วย (ภาษาไทย)
dict-builder/
  pyproject.toml
  src/kaoke_dict/
    __init__.py
    tsv_files.py      # อ่าน/ตรวจ golden.tsv, chat_boost.tsv, overrides.tsv
    lao_text.py       # normalize, segment เป็นพยางค์, is_lao_word
    romanize.py       # พยางค์ลาว → รหัสคาราโอเกะหลัก
    corpus.py         # ดึงข้อความจาก Wikipedia dump, นับ n-gram ของพยางค์
    fetch_sources.py  # CLI: ดาวน์โหลดแหล่งข้อมูล → sources/word_counts.tsv
    build_dict.py     # CLI: word_counts + boost + overrides → lao_karaoke.dict.yaml
  sources/
    LICENSES.md  wordlist.txt  word_counts.tsv  chat_boost.tsv  overrides.tsv
  tests/  test_tsv_files.py  test_lao_text.py  test_romanize.py  test_corpus.py  test_build_dict.py
schema/
  lao_karaoke.schema.yaml  lao_karaoke.dict.yaml  lao_karaoke_abbrev.dict.yaml  default.custom.yaml
tools/
  rime_eval.py        # รัน rime_api_console ด้วยชุดทดสอบ, วัด top-1
  get_librime.ps1     # ดาวน์โหลด librime Windows build
  tests/test_rime_eval.py  tests/fixtures/console_sample.txt
.github/workflows/ci.yml
```

---

### Task 1: ตั้ง repo และแม่แบบไฟล์สำหรับผู้ช่วยลาว

**Files:**
- Create: `.gitignore`, `LICENSE`, `README.md`, `dict-builder/pyproject.toml`, `dict-builder/src/kaoke_dict/__init__.py`, `dict-builder/src/kaoke_dict/tsv_files.py`, `tests/golden.tsv`, `dict-builder/sources/chat_boost.tsv`, `dict-builder/sources/overrides.tsv`, `docs/helpers/golden-guide.md`
- Test: `dict-builder/tests/test_tsv_files.py`

**Interfaces:**
- Produces:
  - `GoldenRow(input: str, expected: str, source: str, note: str)` (dataclass, frozen)
  - `load_golden(path: Path) -> list[GoldenRow]`
  - `load_boost(path: Path) -> dict[str, int]` (คำลาว → weight)
  - `load_overrides(path: Path) -> list[tuple[str, str]]` ((คำลาว, รหัส))
  - `TsvError(ValueError)` ข้อความมี `path:line` และเหตุผล

**รูปแบบไฟล์ (ตายตัว):**
- `tests/golden.tsv` แถวแรกเป็นหัวตาราง `input\texpected\tsource\tnote` โดย `source` ∈ {`seed`, `helper`} ส่วนบรรทัดว่างและบรรทัดที่ขึ้นต้นด้วย `#` ให้ข้าม
- `chat_boost.tsv` หัวตาราง `word\tweight`; `overrides.tsv` หัวตาราง `word\tcode`

- [ ] **Step 1:** `git init` แล้วสร้าง `.gitignore` (Python, `.venv/`, `build/`, `rime-work/`, `librime/`, `*.bz2`) ใส่ข้อความ GPL-3.0 ฉบับเต็มใน `LICENSE` และ README สั้นๆ ที่บอกว่าโปรเจกต์คืออะไรและลิงก์ไปที่ spec
- [ ] **Step 2:** สร้าง `pyproject.toml` (ชื่อ `kaoke-dict`, `requires-python = ">=3.11"`, src layout, extras `test = ["pytest>=8"]`) แล้วรัน `py -m venv .venv` และ `.venv\Scripts\pip install -e "dict-builder[test]"`
- [ ] **Step 3: เขียน test ที่ fail**

```python
def test_load_golden_skips_comments_and_reads_rows(tmp_path):
    p = tmp_path / "g.tsv"
    p.write_text("input\texpected\tsource\tnote\n# c\n\nsabaidi\tສະບາຍດີ\tseed\t\n", encoding="utf-8")
    assert load_golden(p) == [GoldenRow("sabaidi", "ສະບາຍດີ", "seed", "")]

def test_golden_rejects_non_ascii_input(tmp_path):   # input ต้องเป็น a-z และ '
    ...  # แถว "ສະບາຍ\tສະບາຍ\tseed\t" → TsvError ที่มี "g.tsv:2"

def test_golden_rejects_non_lao_expected(tmp_path):  # expected ต้องเป็นอักษรลาวล้วน
    ...  # "sabai\tsabai\tseed\t" → TsvError

def test_golden_rejects_unknown_source(tmp_path):    # source="web" → TsvError
def test_load_boost_parses_int_weights(tmp_path):    # "ຂ້ອຍ\t500000" → {"ຂ້ອຍ": 500000}
def test_load_boost_rejects_bad_weight(tmp_path):    # "ຂ້ອຍ\tabc" → TsvError
def test_repo_golden_file_is_valid():                # load_golden(REPO/"tests/golden.tsv") ไม่ error
```

- [ ] **Step 4:** รัน `.venv\Scripts\pytest dict-builder/tests/test_tsv_files.py -v` ต้อง FAIL (import error)
- [ ] **Step 5:** เขียน `tsv_files.py` ให้ตรวจ input ด้วย regex `^[a-z']+$` และตรวจ expected ว่าทุกตัวอยู่ในช่วง U+0E80–U+0EFF
- [ ] **Step 6:** สร้าง `tests/golden.tsv` ที่มีแถว `seed` ตามนี้ (ผู้ช่วยลาวจะตรวจและเพิ่มแถว `helper` ทีหลัง):
  `sabaidi ສະບາຍດີ`, `khopjai ຂອບໃຈ`, `khobjai ຂອບໃຈ`, `nyang ຫຍັງ`, `gnang ຫຍັງ`, `hak ຮັກ`, `jao ເຈົ້າ`, `lao ລາວ`, `khoi ຂ້ອຍ`, `khoihakjao ຂ້ອຍຮັກເຈົ້າ`, `kinkhao ກິນເຂົ້າ`, `kin'khao ກິນເຂົ້າ`, `pathetlao ປະເທດລາວ`, `bo ບໍ່`, `maen ແມ່ນ`, `honghian ໂຮງຮຽນ`, `khuam ຄວາມ`
  (แถวแบบแชตที่ algebra ยังไม่รองรับ เช่น `huk`→ຮັກ ให้ผู้ช่วยลาวเป็นคนเพิ่ม เพราะต้องยืนยันว่าคนลาวพิมพ์แบบนั้นจริง)
- [ ] **Step 7:** สร้าง `chat_boost.tsv` และ `overrides.tsv` ที่มีแต่หัวตาราง แล้วเขียน `docs/helpers/golden-guide.md` เป็นภาษาไทย ให้อธิบาย: กรอกด้วย Excel/Google Sheets แล้ว export เป็น TSV, คอลัมน์ `input` คือสิ่งที่คนลาวพิมพ์จริงในแชต (กรอกได้หลายแถวต่อคำ), `expected` คือคำที่ควรขึ้นเป็นอันดับ 1, `source` ให้ใส่ `helper` ทุกแถว, เป้าหมาย 200–300 แถว ควรมีทั้งคำเดี่ยว วลี และคำที่รหัสชนกัน (เช่น `khao`) พร้อมตัวอย่าง 5 แถว
- [ ] **Step 8:** รัน pytest ต้อง PASS ทั้งหมด
- [ ] **Step 9:** `git add -A` แล้ว commit ข้อความ `chore: scaffold repo, TSV loaders and helper templates` (รวมไฟล์ spec และ plan ด้วย)

---

### Task 2: Normalize และตัดพยางค์ลาว (`lao_text.py`)

**Files:**
- Create: `dict-builder/src/kaoke_dict/lao_text.py`
- Test: `dict-builder/tests/test_lao_text.py`

**Interfaces:**
- Produces:
  - `normalize(text: str) -> str` ใช้แทน ຫນ→ໜ, ຫມ→ໝ, ຫລ→ຫຼ, ໍາ→ຳ, ลบ U+200B/U+200C/U+200D/U+FEFF และเรียงวรรณยุกต์ที่พิมพ์หลังสระบน/ล่างให้ถูกตำแหน่ง (สระบน/ล่างก่อน แล้วจึงวรรณยุกต์)
  - `segment(text: str) -> list[list[str]]` normalize ก่อน แล้วแยกเป็น "ช่วงอักษรลาว" ที่ถูกตัดด้วยตัวที่ไม่ใช่ลาว (รวมถึง ໆ ຯ และเลขລາວ ໐–໙) แต่ละช่วงเป็น list ของพยางค์
  - `syllables(word: str) -> list[str]` สำหรับคำลาวคำเดียว ถ้ามีตัวที่ไม่ใช่ลาวให้ raise `ValueError`
  - `is_lao_word(s: str) -> bool` ต้องไม่ว่าง และทุกตัวต้องเป็นอักษรลาวที่ใช้สร้างพยางค์ได้

- [ ] **Step 1: เขียน test ที่ fail**

```python
@pytest.mark.parametrize("word,expected", [
    ("ສະບາຍດີ", ["ສະ", "ບາຍ", "ດີ"]),
    ("ຂອບໃຈ", ["ຂອບ", "ໃຈ"]),
    ("ຫຍັງ", ["ຫຍັງ"]),
    ("ເຈົ້າ", ["ເຈົ້າ"]),
    ("ຂ້ອຍຮັກເຈົ້າ", ["ຂ້ອຍ", "ຮັກ", "ເຈົ້າ"]),
    ("ໂຮງຮຽນ", ["ໂຮງ", "ຮຽນ"]),
    ("ປະເທດລາວ", ["ປະ", "ເທດ", "ລາວ"]),
    ("ເມືອງ", ["ເມືອງ"]),
    ("ຄວາມ", ["ຄວາມ"]),
    ("ກວ່າ", ["ກວ່າ"]),
    ("ໄປຫາ", ["ໄປ", "ຫາ"]),
    ("ສາມາດ", ["ສາ", "ມາດ"]),
    ("ກິນເຂົ້າ", ["ກິນ", "ເຂົ້າ"]),
    ("ຕົວ", ["ຕົວ"]),
    ("ແລ້ວ", ["ແລ້ວ"]),
    ("ຫຼາຍ", ["ຫຼາຍ"]),
])
def test_syllables(word, expected): assert syllables(word) == expected

def test_normalize_old_forms():
    assert normalize("ຫນ້າ ຫມາ ຫລາຍ ນໍ້າ ທໍາ") == "ໜ້າ ໝາ ຫຼາຍ ນ້ຳ ທຳ"   # Review Focus 1

def test_normalize_strips_zero_width(): assert normalize("ລາ​ວ") == "ລາວ"

def test_segment_mixed_text():                                         # Review Focus 2
    assert segment("ຂ້ອຍ love ລາວ 123 ສະບາຍດີໆ ຯລຯ") == [["ຂ້ອຍ"], ["ລາວ"], ["ສະ", "ບາຍ", "ດີ"], ["ລ"]]

def test_segment_old_and_new_forms_equal():
    assert segment("ຫລາຍ") == segment("ຫຼາຍ")

def test_is_lao_word():
    assert is_lao_word("ລາວ") and not is_lao_word("") and not is_lao_word("ລາວ1") and not is_lao_word("ດີໆ")
```

- [ ] **Step 2:** รัน `.venv\Scripts\pytest dict-builder/tests/test_lao_text.py -v` ต้อง FAIL
- [ ] **Step 3: เขียน `lao_text.py`** อัลกอริทึมตัดพยางค์ (สแกนจากซ้ายไปขวา; test คือข้อกำหนดที่ใช้จริง):

```text
LEAD = ເ ແ ໂ ໃ ໄ          ABOVE_BELOW = ັ ິ ີ ຶ ື ຸ ູ ົ ໍ      TONE = ່ ້ ໊ ໋ ໌
POST = ະ າ ຳ ຽ           FINALS = ກ ງ ດ ນ ບ ມ ຍ ວ
start  : [LEAD] initial     initial = ຫ+(ງ|ຍ|ນ|ມ|ລ|ວ|ຣ) | consonant ; ตามด้วย ຼ ได้
medial : ວ ถ้าตัวถัดไปคือ (TONE)? (າ|ະ|ັ)          # ຄວາມ, ກວ່າ
body   : ABOVE_BELOW* TONE* POST*                  # ະ จบพยางค์ทันที ไม่มีตัวสะกด
carrier: ອ ถ้ายังไม่มีสระในพยางค์ หรืออยู่หลัง ື/ຶ  # ຂອບ, ເມືອງ
         ວ ถ้าอยู่หลัง ົ หรือเป็นตัวท้ายหลัง ເ..ົ? # ຕົວ
         ຍ หลัง ເ-ີ/ເ-ື (ເ-ຍ)
final  : FINALS หนึ่งตัว ก็ต่อเมื่อพยางค์มีสระแล้ว และพยางค์ไม่ได้ขึ้นต้นด้วย ໃ/ໄ
         และตัวถัดไปไม่ใช่ ABOVE_BELOW/TONE/POST/ຼ (ถ้าใช่ ตัวนี้คือต้นพยางค์ถัดไป)
```

- [ ] **Step 4:** รัน test ต้อง PASS ถ้ามีกรณีที่อัลกอริทึมข้างบนตัดผิด ให้แก้กฎ ห้ามแก้ค่าที่คาดไว้ใน test
- [ ] **Step 5:** commit ข้อความ `feat(dict): Lao normalization and syllable segmentation`

---

### Task 3: แปลงพยางค์เป็นรหัสคาราโอเกะ (`romanize.py`)

**Files:**
- Create: `dict-builder/src/kaoke_dict/romanize.py`
- Test: `dict-builder/tests/test_romanize.py`

**Interfaces:**
- Consumes: `syllables(word)` และ `normalize(text)` จาก Task 2
- Produces:
  - `class UnsupportedLao(ValueError)`
  - `romanize_syllable(syl: str) -> str` ผลเป็นตัวพิมพ์เล็กล้วน ไม่มีช่องว่าง
  - `romanize_word(word: str) -> str` ต่อรหัสของแต่ละพยางค์ด้วยช่องว่างหนึ่งช่อง

**ตารางรหัสหลัก (ค่าที่ spec กำหนด แบบแชต ไม่มีวรรณยุกต์):**

| ส่วน | ค่า |
|---|---|
| ต้น | ກ k · ຂ ຄ kh · ງ ຫງ ng · ຈ j · ສ ຊ s · ຍ ຫຍ ny · ດ d · ຕ t · ຖ ທ th · ນ ໜ n · ບ b · ປ p · ຜ ພ ph · ຝ ຟ f · ມ ໝ m · ຢ y · ລ ຣ ຫຼ l · ວ ຫວ v · ຫ ຮ h · ອ (ว่าง) |
| ควบ ວ | ใส่ `u` หลังพยัญชนะต้น (ຄວາມ → khuam) |
| สระ | ະ ັ າ a · ິ ີ i · ຶ ື ue · ຸ ູ u · ເ e · ແ ae · ໂ ົ o · ອ/ເ-າະ/ັອ o · ເ-ິ ເ-ີ oe · ເ-ຍ ຽ ia · ເ-ືອ uea · ົວ/ວ(สระ) ua · ໄ ໃ ai · ເ-ົາ ao · ຳ am · ໍ o |
| สะกด | ກ k · ງ ng · ດ t · ນ n · ບ p · ມ m · ຍ i · ວ o |

- [ ] **Step 1: เขียน test ที่ fail**

```python
@pytest.mark.parametrize("word,code", [
    ("ສະບາຍດີ", "sa bai di"), ("ຂອບໃຈ", "khop jai"), ("ຫຍັງ", "nyang"), ("ຮັກ", "hak"),
    ("ເຈົ້າ", "jao"), ("ລາວ", "lao"), ("ຂ້ອຍ", "khoi"), ("ເມືອງ", "mueang"),
    ("ໂຮງຮຽນ", "hong hian"), ("ຄວາມ", "khuam"), ("ແມ່ນ", "maen"), ("ບໍ່", "bo"),
    ("ກິນເຂົ້າ", "kin khao"), ("ປະເທດລາວ", "pa thet lao"), ("ໜ້າ", "na"), ("ຫຼາຍ", "lai"),
    ("ເປັນ", "pen"), ("ຕົວ", "tua"), ("ແລ້ວ", "laeo"), ("ຂຽວ", "khiao"), ("ນ້ຳ", "nam"),
])
def test_romanize_word(word, code): assert romanize_word(word) == code

def test_old_form_same_code(): assert romanize_word("ຫນ້າ") == romanize_word("ໜ້າ")

@pytest.mark.parametrize("bad", ["ຆາ", "່ກາ", "ກາ1"])               # Review Focus 3
def test_unsupported_raises(bad):
    with pytest.raises(UnsupportedLao): romanize_word(bad)

def test_output_charset():
    assert re.fullmatch(r"[a-z]+( [a-z]+)*", romanize_word("ຂ້ອຍຮັກເຈົ້າ"))
```

- [ ] **Step 2:** รัน `.venv\Scripts\pytest dict-builder/tests/test_romanize.py -v` ต้อง FAIL
- [ ] **Step 3:** เขียน `romanize.py` ตามตาราง โดยแยกพยางค์เป็น (lead, initial, medial, vowel marks, carrier, final) ก่อน แล้วค่อยเลือกสระจากรูปแบบรวม (เช่น ເ + ົ + າ = ao, ເ + ື + ອ = uea, ເ + ຍ = ia)
- [ ] **Step 4:** รัน test ต้อง PASS
- [ ] **Step 5:** commit ข้อความ `feat(dict): syllable romanizer with chat-style primary codes`

---

### Task 4: แหล่งข้อมูลและการนับความถี่ (`corpus.py`, `fetch_sources.py`)

**Files:**
- Create: `dict-builder/src/kaoke_dict/corpus.py`, `dict-builder/src/kaoke_dict/fetch_sources.py`, `dict-builder/sources/LICENSES.md`, `dict-builder/sources/wordlist.txt`, `dict-builder/sources/word_counts.tsv`
- Test: `dict-builder/tests/test_corpus.py`

**Interfaces:**
- Consumes: `segment`, `syllables`, `is_lao_word` จาก Task 2
- Produces:
  - `wiki_plaintext(xml_bz2: Path) -> Iterator[str]` คืนข้อความจากบทความ (namespace 0) โดยตัด wiki markup แบบง่าย: ลบ `{{…}}`, `<ref>…</ref>`, ตาราง, และ `[[a|b]]`→`b`
  - `count_ngrams(runs: Iterable[list[str]], max_n: int = 4) -> Counter[tuple[str, ...]]` นับ n-gram ของพยางค์ที่ติดกันภายในช่วงอักษรลาวเดียวกัน
  - `word_counts(words: Iterable[str], ngrams: Counter, min_single: int = 3) -> dict[str, int]` นับความถี่ของคำตาม tuple ของพยางค์ใน `ngrams` และเพิ่มพยางค์เดี่ยวทุกพยางค์ที่พบอย่างน้อย `min_single` ครั้งเป็นคำด้วย
  - CLI `python -m kaoke_dict.fetch_sources` ดาวน์โหลด `https://dumps.wikimedia.org/lowiki/latest/lowiki-latest-pages-articles.xml.bz2` ไปที่ `build/` แล้วอ่าน `sources/wordlist.txt` และเขียน `sources/word_counts.tsv` (หัวตาราง `word\tcount` เรียงจากมากไปน้อย)

- [ ] **Step 1: เขียน test ที่ fail**

```python
def test_count_ngrams_within_runs_only():
    c = count_ngrams([["ສະ", "ບາຍ", "ດີ"], ["ລາວ"]], max_n=2)
    assert c[("ສະ", "ບາຍ")] == 1 and c[("ດີ", "ລາວ")] == 0 and c[("ລາວ",)] == 1

def test_word_counts_uses_syllable_tuples():
    ng = Counter({("ສະ", "ບາຍ", "ດີ"): 5, ("ລາວ",): 7, ("ດີ",): 2})
    assert word_counts(["ສະບາຍດີ"], ng, min_single=3) == {"ສະບາຍດີ": 5, "ລາວ": 7}

def test_word_counts_normalizes_wordlist_entries():                    # Review Focus 1
    assert word_counts(["ຫລາຍ"], Counter({("ຫຼາຍ",): 4}), min_single=99) == {"ຫຼາຍ": 4}

def test_word_counts_skips_invalid_words():
    assert word_counts(["", "abc", "ດີໆ"], Counter(), min_single=99) == {}

def test_wiki_plaintext_strips_markup(tmp_path):
    # สร้างไฟล์ bz2 ขนาดเล็กที่มี <page><ns>0</ns><revision><text>ລາວ {{x}} [[ວຽງຈັນ|ນະຄອນ]]<ref>r</ref></text>…
    assert list(wiki_plaintext(p)) == ["ລາວ  ນະຄອນ"]   # ns≠0 ต้องถูกข้าม
```

- [ ] **Step 2:** รัน `.venv\Scripts\pytest dict-builder/tests/test_corpus.py -v` ต้อง FAIL
- [ ] **Step 3:** เขียน `corpus.py` ให้อ่าน XML แบบ stream ด้วย `xml.etree.ElementTree.iterparse` ร่วมกับ `bz2.open` เพราะห้ามโหลด dump ทั้งไฟล์ลงหน่วยความจำ
- [ ] **Step 4:** รัน test ต้อง PASS
- [ ] **Step 5: ค้นหารายการคำลาว** ให้หาแหล่งที่มีสัญญาอนุญาตตาม Global Constraints (เช่น รายการคำ Hunspell/LibreOffice ภาษาลาว หรือคลังคำจากโปรเจกต์ NLP ภาษาลาวแบบเปิด) แล้วรวมเป็น `sources/wordlist.txt` (บรรทัดละคำ, normalize แล้ว, ไม่ซ้ำ) ใน `LICENSES.md` ให้บันทึกแต่ละแหล่งเป็นแถวที่มีชื่อ URL สัญญาอนุญาต วันที่ดึง และจำนวนคำ Lao Wikipedia (CC BY-SA 4.0) ก็ต้องมีแถวด้วย ถ้าไม่พบแหล่งที่สัญญาอนุญาตผ่าน ให้ใช้เฉพาะคำจาก n-gram ของ Wikipedia: ทุกลำดับพยางค์ 2–4 พยางค์ที่พบอย่างน้อย 20 ครั้ง และบันทึกเรื่องนี้ไว้ใน `LICENSES.md`
- [ ] **Step 6:** รัน `.venv\Scripts\python -m kaoke_dict.fetch_sources` ผลที่คาด: ได้ `sources/word_counts.tsv` และพิมพ์สรุปจำนวนคำ ถ้าน้อยกว่า 20,000 คำให้เขียนไว้ใน README (ตาม spec ตัวเลขนี้เป็นเป้า ไม่ใช่ข้อบังคับ)
- [ ] **Step 7:** commit ข้อความ `feat(dict): corpus frequency counting and licensed sources` (commit `word_counts.tsv` ด้วย แต่ไม่ commit ไฟล์ dump)

---

### Task 5: สร้างไฟล์ dict (`build_dict.py`)

**Files:**
- Create: `dict-builder/src/kaoke_dict/build_dict.py`, `schema/lao_karaoke.dict.yaml` (ไฟล์ที่สร้างได้ และ commit ไว้)
- Test: `dict-builder/tests/test_build_dict.py`

**Interfaces:**
- Consumes: `load_boost`, `load_overrides` (Task 1), `romanize_word`, `UnsupportedLao` (Task 3)
- Produces:
  - `DictEntry(text: str, code: str, weight: int)` (dataclass, frozen)
  - `build_entries(counts: dict[str, int], boost: dict[str, int], overrides: list[tuple[str, str]]) -> tuple[list[DictEntry], list[str]]` คืนค่า (รายการ entry, รายการคำที่ข้าม)
  - `render_dict(entries: list[DictEntry], version: str) -> str`
  - CLI `python -m kaoke_dict.build_dict --out schema/lao_karaoke.dict.yaml` พิมพ์จำนวน entry และจำนวนคำที่ข้าม

**กฎ:** `weight = max(count, boost.get(word, 0))` โดยคำที่มีแค่ใน boost ก็ต้องถูกใส่ด้วย, override ใช้เพิ่มรหัสสำรองให้คำ (น้ำหนักเท่ากับรหัสหลัก), เรียงตาม weight จากมากไปน้อย แล้วจึงตามข้อความ (ให้ผลลัพธ์คงที่)

- [ ] **Step 1: เขียน test ที่ fail**

```python
def test_build_entries_weight_and_boost():
    e, skipped = build_entries({"ລາວ": 10}, {"ລາວ": 50, "ຂ້ອຍ": 99}, [])
    assert e == [DictEntry("ຂ້ອຍ", "khoi", 99), DictEntry("ລາວ", "lao", 50)] and skipped == []

def test_build_entries_skips_unromanizable():                         # Review Focus 3
    e, skipped = build_entries({"ຆາ": 5, "ລາວ": 3}, {}, [])
    assert [x.text for x in e] == ["ລາວ"] and skipped == ["ຆາ"]

def test_override_adds_alternate_code():
    e, _ = build_entries({"ຮັກ": 8}, {}, [("ຮັກ", "huk")])
    assert DictEntry("ຮັກ", "hak", 8) in e and DictEntry("ຮັກ", "huk", 8) in e

def test_render_dict_header_and_rows():
    out = render_dict([DictEntry("ລາວ", "lao", 50)], "2026.12.14")
    assert out.startswith("# Rime dictionary\n---\nname: lao_karaoke\nversion: \"2026.12.14\"\nsort: by_weight\n")
    assert out.endswith("...\n\nລາວ\tlao\t50\n")
```

- [ ] **Step 2:** รัน `.venv\Scripts\pytest dict-builder/tests/test_build_dict.py -v` ต้อง FAIL
- [ ] **Step 3:** เขียน `build_dict.py` ให้ header มี `use_preset_vocabulary: false`
- [ ] **Step 4:** รัน test ต้อง PASS
- [ ] **Step 5:** รัน `.venv\Scripts\python -m kaoke_dict.build_dict --out schema/lao_karaoke.dict.yaml` ผลที่คาด: สร้างไฟล์สำเร็จและพิมพ์จำนวน entry
- [ ] **Step 6:** commit ข้อความ `feat(dict): build lao_karaoke.dict.yaml`

---

### Task 6: Schema, คำย่อแชต และ default.custom.yaml

**Files:**
- Create: `schema/lao_karaoke.schema.yaml`, `schema/lao_karaoke_abbrev.dict.yaml`, `schema/default.custom.yaml`

**Interfaces:**
- Produces: `schema_id: lao_karaoke`; translator namespaces `translator` (script), `abbrev` (table), `custom_phrase` (table, `user_dict: lao_karaoke_custom_phrase`, `db_class: stabledb`) แผนที่ 3 จะ patch namespace เหล่านี้ผ่าน `lao_karaoke.custom.yaml`

**เนื้อหาที่กำหนด:**
- `engine/processors`: ascii_composer, recognizer, key_binder, speller, selector, navigator, express_editor (**ไม่มี** punctuator)
- `engine/segmentors`: ascii_segmentor, matcher, abc_segmentor, fallback_segmentor
- `engine/translators`: script_translator, table_translator@abbrev, table_translator@custom_phrase
- `engine/filters`: uniquifier
- `menu/page_size: 9`; `ascii_composer/switch_key`: `Shift_L: commit_code`, `Shift_R: commit_code`; `key_binder/bindings`: `minus`→`Page_Up`, `equal`→`Page_Down` (when: has_menu)
- `speller`: `alphabet: "abcdefghijklmnopqrstuvwxyz'"`, `delimiter: " '"`, `algebra` เริ่มต้นตามนี้ แล้วปรับตาม golden ของผู้ช่วยลาว:

```yaml
- derive/^ny/y/
- derive/^ny/gn/
- derive/^j/ch/
- derive/^s/x/
- derive/^s/z/
- derive/^v/w/
- derive/^kh/k/
- derive/^ph/p/
- derive/^th/t/
- derive/p$/b/
- derive/t$/d/
- derive/k$/g/
- derive/ae/e/
- derive/uea$/ua/
- derive/ue/eu/
- derive/ai$/ay/
- derive/ao$/au/
- derive/oe/eu/
- abbrev/^([a-z]).+$/$1/
```

- `translator`: `dictionary: lao_karaoke`, `enable_user_dict: true`, `enable_sentence: true`, `enable_completion: true`
- `abbrev`: `dictionary: lao_karaoke_abbrev`, `enable_sentence: false`, `enable_completion: false`, `enable_user_dict: false`, `initial_quality: 2`
- `lao_karaoke_abbrev.dict.yaml` เริ่มต้นด้วย: `y ຫຍັງ`, `h ເຮັດ`, `kj ຂອບໃຈ`, `sbd ສະບາຍດີ` (ผู้ช่วยลาวตรวจและเพิ่มทีหลัง)
- `default.custom.yaml`: `patch: { schema_list: [ { schema: lao_karaoke } ] }`

- [ ] **Step 1:** เขียนทั้ง 3 ไฟล์
- [ ] **Step 2:** ตรวจรูปแบบ YAML ด้วย `.venv\Scripts\python -c "import yaml,sys;[yaml.safe_load(open(f,encoding='utf-8').read().split('\n...')[0]) for f in sys.argv[1:]]" schema/lao_karaoke.schema.yaml schema/default.custom.yaml` (เพิ่ม `pyyaml` ใน extras `test`) ต้องไม่มี error การทดสอบพฤติกรรมจริงอยู่ใน Task 7
- [ ] **Step 3:** commit ข้อความ `feat(schema): lao_karaoke schema, abbreviations and default list`

---

### Task 7: ชุดทดสอบกับ RIME จริง (`tools/rime_eval.py`)

**Files:**
- Create: `tools/get_librime.ps1`, `tools/rime_eval.py`, `tools/tests/test_rime_eval.py`, `tools/tests/fixtures/console_sample.txt`

**Interfaces:**
- Consumes: `load_golden` (Task 1), ไฟล์ใน `schema/` (Task 5–6)
- Produces:
  - `parse_menu(console_output: str) -> list[list[str]]` คืนรายการ candidate ของแต่ละหน้าจอเมนูที่ console พิมพ์ออกมา ตามลำดับ
  - `prepare_workdir(schema_dir: Path, work: Path) -> None` คัดลอก `schema/*` และ `default.yaml` จาก rime-prelude (`https://raw.githubusercontent.com/rime/rime-prelude/master/default.yaml`, LGPL) ไปที่ `work/`
  - `run_console(console_exe: Path, work: Path, lines: list[str]) -> str`
  - `top1_rate(rows: list[GoldenRow], menus: list[list[str]]) -> float`
  - CLI `python tools/rime_eval.py --console <exe> --golden tests/golden.tsv [--min-top1 0.90]` พิมพ์ผลแต่ละแถวที่ผิด (input, expected, 3 คำแรกที่ได้) และอัตรา top-1 แยกตาม `seed`/`helper` และ exit 1 ถ้าแถว `helper` มีอย่างน้อย 200 แถวแต่อัตราต่ำกว่า `--min-top1` (ถ้ายังไม่ถึง 200 แถว ให้แค่รายงานผล)

- [ ] **Step 1:** เขียน `get_librime.ps1` ให้ดาวน์โหลด asset Windows msvc x64 ของ librime release `1.13.1` จาก `https://github.com/rime/librime/releases` แล้วแตกไฟล์ไปที่ `librime/` จากนั้นรันและตรวจว่ามี `librime/dist/bin/rime_api_console.exe` กับ `rime.dll` ถ้าไม่มี ให้หยุดแล้วรายงาน อย่าเดาวิธีอื่นเอง
- [ ] **Step 2:** เตรียม `rime-work/` ด้วย `prepare_workdir` (ทำด้วยมือครั้งแรก) แล้วรัน console โดยป้อน `sabai` ตามด้วย `{Escape}` บันทึกผลจริงลง `fixtures/console_sample.txt` ไฟล์นี้คือรูปแบบผลลัพธ์จริงที่ parser ต้องอ่านได้
- [ ] **Step 3: เขียน test ที่ fail**

```python
def test_parse_menu_reads_fixture():
    menus = parse_menu((FIX / "console_sample.txt").read_text(encoding="utf-8"))
    assert menus and menus[0][0] == "ສະບາຍ"      # ค่าตามที่บันทึกจริงใน fixture

def test_top1_rate():
    rows = [GoldenRow("a", "ກ", "seed", ""), GoldenRow("b", "ຂ", "seed", "")]
    assert top1_rate(rows, [["ກ", "x"], ["x", "ຂ"]]) == 0.5
```

- [ ] **Step 4:** รัน `.venv\Scripts\pytest tools/tests -v` ต้อง FAIL แล้วเขียน `rime_eval.py` ให้ปิดท้ายแต่ละ input ด้วย `{Escape}` เพื่อล้าง composition จากนั้นรัน test อีกครั้ง ต้อง PASS
- [ ] **Step 5: เพิ่มกรณีทดสอบพฤติกรรม** ใน `tools/tests/test_rime_eval.py` (mark `@pytest.mark.rime` ให้ข้ามได้ถ้าไม่มี `librime/`):

```python
def test_phrase_without_delimiters(rime):      # Review Focus 4
    assert rime.first("khoihakjao") == "ຂ້ອຍຮັກເຈົ້າ" and rime.first("kinkhao") == "ກິນເຂົ້າ"
def test_manual_delimiter(rime):               assert rime.first("kin'khao") == "ກິນເຂົ້າ"
def test_spelling_variants(rime):              assert rime.first("gnang") == rime.first("nyang") == "ຫຍັງ"
def test_digit_selects_candidate(rime):        # Review Focus 5
    second = rime.menu("sabai")[1]; assert rime.commit("sabai2") == second
def test_enter_commits_raw(rime):              assert rime.commit("sabai{Return}") == "sabai"
def test_learning_promotes_choice(rime):       # spec 5.5
    second = rime.menu("khao")[1]
    for _ in range(3): rime.commit("khao2")
    assert rime.first("khao") == second
def test_ascii_punctuation(rime):              assert rime.commit("lao{Return}.") == "lao."
```

  fixture `rime` (ใน `tools/tests/conftest.py`) ต้องสร้าง `rime-work/` ใหม่ทุกครั้งที่เริ่ม session เพื่อให้ user dict ว่าง และมี helper `menu(input) -> list[str]`, `first(input) -> str`, `commit(keys) -> str`
- [ ] **Step 6:** รัน `.venv\Scripts\pytest tools/tests -v -m rime` แล้วแก้ algebra/boost/overrides จนผ่าน ห้ามแก้ค่าที่คาดไว้ใน test ถ้าคิดว่าค่าที่คาดผิด ให้หยุดแล้วถามผู้ใช้
- [ ] **Step 7:** รัน `.venv\Scripts\python tools/rime_eval.py --console librime/dist/bin/rime_api_console.exe --golden tests/golden.tsv` ผลที่คาด: แถว `seed` ทั้งหมดได้ top-1
- [ ] **Step 8:** commit ข้อความ `test: RIME console evaluation harness and behavior tests`

---

### Task 8: CI บน GitHub Actions

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1:** สร้าง workflow ที่รันบน `push` และ `pull_request` ด้วย runner `windows-latest` ขั้นตอนคือ: checkout → `actions/setup-python` 3.13 → `pip install -e "dict-builder[test]"` → `pytest dict-builder/tests` → `python -m kaoke_dict.build_dict --out build/check.dict.yaml` แล้วเทียบกับ `schema/lao_karaoke.dict.yaml` ด้วย `git diff --no-index --exit-code` (ป้องกันลืม build ใหม่) → `pwsh tools/get_librime.ps1` → `pytest tools/tests` → `python tools/rime_eval.py ... --min-top1 0.90`
- [ ] **Step 2:** ตรวจ syntax ของไฟล์ด้วย `.venv\Scripts\python -c "import yaml;yaml.safe_load(open('.github/workflows/ci.yml'))"`
- [ ] **Step 3:** commit ข้อความ `ci: run dictionary and RIME tests on Windows`
- [ ] **Step 4:** (ต้องได้รับอนุญาตจากผู้ใช้ก่อน) สร้าง repo สาธารณะบน GitHub ด้วย `gh repo create` แล้ว push และดูว่า CI ผ่าน ถ้ายังไม่ได้รับอนุญาต ให้ข้ามและเขียนบอกไว้ในรายงาน

---

## จุดตรวจกับผู้ช่วยลาว (ไม่ใช่งานโค้ด)

- **หลัง Task 1:** ส่ง `docs/helpers/golden-guide.md` และ `tests/golden.tsv` ให้ผู้ช่วยกรอกแถว `helper` 200–300 แถว
- **หลัง Task 7:** นำแถวที่ผิดจาก `rime_eval.py` ไปให้ผู้ช่วยตัดสิน แล้วปรับ `chat_boost.tsv`, `overrides.tsv`, algebra และ `lao_karaoke_abbrev.dict.yaml` จนอัตรา top-1 ของแถว `helper` ≥ 90%
