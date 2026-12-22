# Manual-test sign-off: Kaoke Typing v<a.b.c>

<!--
O1: the release job refuses to publish v<a.b.c> unless this file exists as
docs/release/signoff/v<a.b.c>.md in the tagged commit and is complete
(python tools/check_signoff.py --version <a.b.c>).

วิธีใช้: คัดลอกไฟล์นี้เป็น docs/release/signoff/v<a.b.c>.md (เช่น v0.1.1.md)
ทำ docs/testing/manual-install-test.md ครบบน Windows 10 และ Windows 11 ด้วย
ตัวติดตั้งจาก commit ที่จะติดแท็ก แล้วกรอกทุกช่องแทน <...> ผลแต่ละข้อใส่ได้แค่
pass หรือ n/a (n/a ต้องเขียนเหตุผลในช่อง Notes) ถ้าข้อใด fail ห้ามออก release
commit ไฟล์นี้ก่อน push แท็ก v<a.b.c>

Fields (one line each, checked by tools/check_signoff.py):
  Version       v<a.b.c>, the tag
  Tested build  the CI run (URL or id) and the installer's SHA-256 you tested
  Tester        who ran the tests (name or GitHub login)
  Date          the day the tests finished, YYYY-MM-DD
  Approver      who approves the release (the `release` environment reviewer)
-->

Version: v<a.b.c>
Tested build: <CI run URL or id>, installer SHA-256 <sha256>
Tester: <name>
Date: <YYYY-MM-DD>
Approver: <name>

## OS builds

<!-- One row per machine or VM. `winver` shows the build (e.g. 19045.5247,
26100.2605). At least one Windows 10 and one Windows 11 row. -->

| Machine | Windows edition and version | Build | Architecture |
| --- | --- | --- | --- |
| <VM or PC name> | <Windows 10 Pro 22H2> | <19045.xxxx> | <x64> |
| <VM or PC name> | <Windows 11 Pro 24H2> | <26100.xxxx> | <x64> |

## Sections of docs/testing/manual-install-test.md

<!-- Result: pass or n/a (n/a needs a note). Put details, OS differences
and the filled-in results table in the Notes column or below. -->

| Section | Result | Notes |
| --- | --- | --- |
| 0. เตรียมไฟล์ | <pass / n/a> | |
| 1. คำเตือน SmartScreen | <pass / n/a> | |
| 2. ติดตั้งแบบปกติ (Review Focus 3) | <pass / n/a> | |
| 3. พิมพ์ภาษาลาว | <pass / n/a> | |
| 4. อยู่ร่วมกับ Weasel ตัวจริง (Review Focus 1) | <pass / n/a> | |
| 5. อัปเกรดทับเวอร์ชันเก่า (Review Focus 2) | <pass / n/a> | |
| 6. ติดตั้งแบบเงียบ `/S` (Review Focus 4) | <pass / n/a> | |
| 7. ถอนการติดตั้งขณะใช้งาน (Review Focus 5) | <pass / n/a> | |
| 8. แอป UWP/Store และแอปสิทธิ์ต่ำยังพิมพ์ได้ (Task 8) | <pass / n/a> | |
| 9. บัญชีที่สองบนเครื่องเดียวกันเชื่อมต่อ pipe ไม่ได้ (Task 8) | <pass / n/a> | |
| 10. รีสตาร์ต KaokeServer ขณะแอปยังใช้ IME อยู่ (Task 8 fix round 1) | <pass / n/a> | |
| 11. ติดตั้งโดยบัญชีที่ไม่ใช่ผู้ใช้หน้าจอ: SYSTEM และ admin คนอื่น (fix wave I1/I2) | <pass / n/a> | |
| 12. Start menu search ไม่ล่มเมื่อ KaokeServer หยุดหรือรีสตาร์ต (FIELD-2) | <pass / n/a> | |
| 13. ความปลอดภัยของ IPC (Pass B: H1, M1, M2, M3, L1, L2, L5, T7) | <pass / n/a> | |
| 14. KaokeServer ตัวเดียวหลัง sign in (FIELD-4) | <pass / n/a> | |
| 15. ตารางສະຫຼະ/ພະຍັນຊະນະ และโหมดตัวอักษร | <pass / n/a> | |
| 16. หน้าต่างตั้งค่า: ปุ่มเลือกคำและคำย่อ | <pass / n/a> | |

## Known issues accepted for this release

<!-- None, or each issue with a link. -->
