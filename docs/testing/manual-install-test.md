# ทดสอบตัวติดตั้ง Kaoke Typing ด้วยมือ

รายการนี้ใช้ตรวจตัวติดตั้งที่ CI สร้าง (`.github/workflows/build-installer.yml`)
บนเครื่องจริงหรือ VM ก่อนปล่อยเวอร์ชัน ทำครบทุกข้อบน **Windows 10** และ **Windows 11**
(x64 ทั้งคู่; ถ้ามีเครื่อง Windows 11 ARM64 หรือ Windows 10 32 บิต ให้ทำข้อ 1–3 เพิ่ม)
แล้วกรอกตารางผลท้ายไฟล์ลงใน PR

ควรใช้ VM ที่ทำ snapshot ไว้ก่อนเริ่ม เพราะต้องติดตั้งและถอนหลายรอบ และหัวข้อ 4
ต้องมี Weasel ตัวจริงติดตั้งอยู่

ค่าที่ใช้ตรวจ (จาก `docs/identity.md`):

| รายการ | ค่า |
| --- | --- |
| โฟลเดอร์ติดตั้ง | `C:\Program Files\KaokeTyping` (Windows 10 ARM64 ใช้ตัว 32 บิต: `C:\Program Files (x86)\KaokeTyping`) |
| ข้อมูลผู้ใช้ | `%AppData%\KaokeTyping` |
| Registry | `HKLM\SOFTWARE\KaokeTyping`, `HKCU\Software\KaokeTyping` |
| Uninstall key | `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\KaokeTyping` |
| TSF CLSID | `{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}` |
| Language profile | `{3B20938B-F624-47A1-B56B-490C9ADEAEB4}` |
| ค่าภาษาลาว | `0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}{3B20938B-F624-47A1-B56B-490C9ADEAEB4}` |
| Log | `%TEMP%\rime.kaoke` |

คำสั่ง PowerShell ที่ใช้บ่อย (เปิด PowerShell แบบ **Run as administrator**):

```powershell
$tip = '0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}{3B20938B-F624-47A1-B56B-490C9ADEAEB4}'
# 1) รายการภาษาของผู้ใช้
Get-WinUserLanguageList | Format-List LanguageTag, InputMethodTips
# 2) ค่าใน User Profile ที่ KaokeSetup ตรวจหลังติดตั้ง
(Get-Item 'HKCU:\Control Panel\International\User Profile\lo' -ErrorAction SilentlyContinue).Property
# 3) โปรเซสและ service
Get-Process KaokeServer -ErrorAction SilentlyContinue
Get-Service KaokeTypingInputService -ErrorAction SilentlyContinue
# 4) TSF registration
Test-Path 'HKLM:\SOFTWARE\Microsoft\CTF\TIP\{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}'
```

## 0. เตรียมไฟล์

- [ ] ดาวน์โหลด artifact `kaoke-typing-installer` จากรอบ CI ที่เขียว (หรือจาก Release)
  แตก zip จะได้ `kaoke-typing-<version>-installer.exe` และ `SHA256SUMS`
- [ ] ตรวจ SHA-256: `(Get-FileHash kaoke-typing-*-installer.exe).Hash.ToLower()`
  ต้องตรงกับบรรทัดใน `SHA256SUMS`
- [ ] คลิกขวาที่ไฟล์ → Properties → Details: Product name = Kaoke Typing, version ตรงกับชื่อไฟล์

## 1. คำเตือน SmartScreen

ตัวติดตั้งยังไม่ได้เซ็น Authenticode (ดู `docs/release/signpath.md`) Windows จึงเตือนครั้งแรก

- [ ] ดับเบิลคลิกตัวติดตั้ง จะเห็นหน้าต่างสีน้ำเงิน "Windows protected your PC"
- [ ] กด **More info** แล้วจะเห็น App: `kaoke-typing-<version>-installer.exe`, Publisher: Unknown publisher
- [ ] กด **Run anyway** แล้ว UAC ถามสิทธิ์ผู้ดูแลระบบ กด Yes
- [ ] จดไว้ว่าข้อความที่เห็นตรงกับที่เขียนในเอกสารสำหรับผู้ใช้หรือไม่

(ถ้าดาวน์โหลดผ่านเบราว์เซอร์ Edge/Chrome อาจเตือนก่อนอีกชั้น: เลือก Keep / Keep anyway)

## 2. ติดตั้งแบบปกติ (Review Focus 3)

- [ ] ติดตั้งแบบปกติ: Welcome → Install → Finish ไม่มีหน้าเลือกโฟลเดอร์
- [ ] KaokeSetup อาจถามโฟลเดอร์ข้อมูลผู้ใช้: ใช้ค่าเริ่มต้น (`%AppData%\KaokeTyping`)
- [ ] ติดตั้งเสร็จโดยไม่มีข้อความผิดพลาด และ **ไม่มีหน้าต่าง error ของ WinSparkle**
  (ตอนนี้ `EdDSAPub` ใน `WeaselServer.rc` ยังเป็น placeholder: KaokeServer ต้องเริ่มได้เงียบ ๆ)
- [ ] `Get-Process KaokeServer` เจอโปรเซส และมีไอคอนในถาด (tray)
- [ ] **ทันทีหลังติดตั้ง** (ไม่ต้อง sign out หรือ restart) กด **Win+Space** แล้วเห็น
  "ລາວ" พร้อม "Kaoke Typing"
- [ ] `Get-WinUserLanguageList` มี `LanguageTag : lo` และ `InputMethodTips` มี
  `0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}{3B20938B-F624-47A1-B56B-490C9ADEAEB4}`
- [ ] `HKCU\Control Panel\International\User Profile\lo` มีค่าชื่อ
  `0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}{3B20938B-F624-47A1-B56B-490C9ADEAEB4}`
- [ ] Settings → Time & language → Language & region: ลาว มีแป้น Kaoke Typing
- [ ] ไฟล์ใน `C:\Program Files\KaokeTyping`: `KaokeServer.exe`, `KaokeDeployer.exe`,
  `KaokeSetup.exe`, `rime.dll`, `WinSparkle.dll`, `kaoke*.dll`, `uninstall.exe`, `data\`
  และ **ไม่มี** `*.ime`, `curl.exe`, `7z.exe`, `rime-install.bat`, `data\opencc`, `data\preview`
- [ ] `C:\Windows\System32\kaoke*.dll` มีอยู่ (และ `SysWOW64\kaoke.dll` บน Windows 64 บิต)
- [ ] `%AppData%\KaokeTyping` ถูกสร้าง มี `build\lao_karaoke.prism.bin` (deploy สำเร็จ)
- [ ] Update check อัตโนมัติปิดอยู่: `HKCU\Software\KaokeTyping\Updates` ไม่มี
  `CheckForUpdates` = 1 และไม่มีหน้าต่าง "check for updates automatically?"

## 3. พิมพ์ภาษาลาว

ในแต่ละแอป เลือก ລາວ / Kaoke Typing แล้วพิมพ์ `sabaidi`:

| แอป | ผลที่ต้องได้ |
| --- | --- |
| Notepad | กล่องตัวเลือกแสดง ສະບາຍດີ เป็นตัวแรก กด Space ได้ ສະບາຍດີ |
| Chrome (ช่องค้นหาหรือ textarea) | เหมือนกัน |
| Word | เหมือนกัน |
| แอป Store (Sticky Notes) | เหมือนกัน |

- [ ] กล่องตัวเลือกใช้ฟอนต์ **Phetsarath OT** (ถ้าติดตั้งฟอนต์นี้ไว้; ถ้าไม่มี ใช้ Leelawadee UI)
  อ่านตัวลาวได้ ไม่เป็นสี่เหลี่ยม
- [ ] ข้อความที่พิมพ์ไม่ออกจากเครื่อง: ระหว่างพิมพ์ไม่มีการเชื่อมต่อเครือข่ายจาก
  KaokeServer.exe (Resource Monitor → Network → กรอง KaokeServer.exe)

## 4. อยู่ร่วมกับ Weasel ตัวจริง (Review Focus 1)

ติดตั้ง Weasel ตัวจริง (https://github.com/rime/weasel/releases) ก่อนหรือหลัง Kaoke Typing ก็ได้ ทำทั้งสองลำดับถ้ามีเวลา

- [ ] ทั้งสองตัวติดตั้งได้ Win+Space เห็นทั้ง Weasel (ใต้ภาษาจีน) และ Kaoke Typing (ใต้ ລາວ)
- [ ] สลับใช้ได้ทั้งคู่ใน Notepad: Weasel พิมพ์จีนได้ Kaoke Typing พิมพ์ `sabaidi` ได้ ສະບາຍດີ
- [ ] โปรเซสแยกกัน: `Get-Process WeaselServer, KaokeServer` เจอทั้งสอง
- [ ] ข้อมูลแยกกัน: Weasel ใช้ `%AppData%\Rime` Kaoke ใช้ `%AppData%\KaokeTyping`
- [ ] ถอน **Kaoke Typing** แล้ว:
  - [ ] Weasel ยังอยู่ใน Win+Space และพิมพ์ได้
  - [ ] `%AppData%\Rime` ยังอยู่ ไฟล์ไม่เปลี่ยน (เทียบเวลาแก้ไขก่อนและหลัง)
  - [ ] `HKCU\Software\Rime`, `HKLM\SOFTWARE\Rime` (หรือ `WOW6432Node\Rime`) ยังอยู่
  - [ ] `HKLM\...\Uninstall\Weasel` ยังอยู่ และ `C:\Program Files\Rime` ไม่ถูกแตะ
  - [ ] `C:\Windows\System32\weasel*.dll` ยังอยู่
- [ ] ติดตั้ง Kaoke Typing กลับ แล้วถอน **Weasel**: Kaoke Typing ยังใช้ได้

## 5. อัปเกรดทับเวอร์ชันเก่า (Review Focus 2)

ใช้ตัวติดตั้งรุ่นเก่า (หรือรุ่นเดียวกันสองรอบ ถ้ายังไม่มีรุ่นเก่า)

- [ ] ติดตั้งรุ่นเก่า แล้วพิมพ์คำที่ไม่ใช่ตัวเลือกแรกหลายครั้ง (เลือกตัวเลือกที่ 2 หรือ 3
  ของรหัสเดิมซ้ำ 3–4 ครั้ง) จนคำนั้นขึ้นมาเป็นตัวแรก จดรหัสและคำไว้
- [ ] จดรายการไฟล์และเวลาแก้ไขใน `%AppData%\KaokeTyping` (โดยเฉพาะ `lao_karaoke.userdb`)
- [ ] ติดตั้งรุ่นใหม่ทับ (ขณะ KaokeServer กำลังทำงาน) ติดตั้งเสร็จโดยไม่มี error
  (อาจขอ restart เพราะ DLL เก่ายังถูกโหลด ตอบตามที่ต้องการ)
- [ ] `%AppData%\KaokeTyping` ยังอยู่ครบ และ **คำที่เรียนรู้ยังขึ้นเป็นตัวแรก**
- [ ] ภาษาลาวกลับมาใน Win+Space และ `Get-WinUserLanguageList` (การอัปเกรดถอนแล้วลงใหม่
  ลำดับภาษาในรายการอาจเปลี่ยน ให้จดไว้)
- [ ] เมนู Programs and Features มี Kaoke Typing รายการเดียว version เป็นรุ่นใหม่

## 6. ติดตั้งแบบเงียบ `/S` (Review Focus 4)

เริ่มจากเครื่องที่ยังไม่มี Kaoke Typing:

```powershell
$p = Start-Process .\kaoke-typing-<version>-installer.exe -ArgumentList '/S' -Verb RunAs -Wait -PassThru
$p.ExitCode   # ต้องเป็น 0
```

- [ ] exit code = 0
- [ ] **ไม่มีหน้าต่างใดค้างหรือเด้งขึ้น** ระหว่างและหลังติดตั้ง (ไม่มีกล่องของ KaokeSetup,
  ไม่มี message box, ไม่มีหน้าต่าง WinSparkle จาก placeholder key)
- [ ] `Get-Process KaokeServer` เจอ, Win+Space เห็น ລາວ / Kaoke Typing, พิมพ์ `sabaidi` ได้
- [ ] ค่าใน `Get-WinUserLanguageList` และ `User Profile\lo` เหมือนข้อ 2
- [ ] ถอนแบบเงียบ: `Start-Process 'C:\Program Files\KaokeTyping\uninstall.exe' -ArgumentList '/S' -Wait`
  (uninstaller ของ NSIS คัดลอกตัวเองไป %TEMP% แล้วคืนค่าทันที รอสัก 10 วินาทีก่อนตรวจ)
  แล้วตรวจตามข้อ 7

## 7. ถอนการติดตั้งขณะใช้งาน (Review Focus 5)

- [ ] เปิด Notepad เลือก Kaoke Typing พิมพ์ค้างไว้ (มีกล่องตัวเลือกเปิดอยู่)
- [ ] ถอนผ่าน Settings → Apps → Kaoke Typing → Uninstall
- [ ] ถอนเสร็จโดยไม่มี error (อาจขอ restart เพราะ `kaoke.dll` ยังถูก Notepad โหลดอยู่)
- [ ] `Get-Process KaokeServer` ไม่เจอ และไม่ถูกเปิดขึ้นใหม่หลังสลับแอปไปมา
- [ ] `Get-Service KaokeTypingInputService` ไม่เจอ
- [ ] Win+Space ไม่มี Kaoke Typing อีก (ถ้าต้องปิด Notepad หรือ sign out ก่อน ให้จดไว้)
- [ ] `HKCU\Control Panel\International\User Profile\lo` ไม่มีค่า `0454:{BCE10CA4-…}{3B20938B-…}`
- [ ] **จดผล:** `Get-WinUserLanguageList` หลังถอนยังมี `lo` (ລາວ) ค้างอยู่หรือไม่
  ถ้ามี `InputMethodTips` ว่างหรือเหลือแป้นอื่น
- [ ] `Test-Path 'HKLM:\SOFTWARE\Microsoft\CTF\TIP\{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}'` = False
- [ ] `HKLM\SOFTWARE\KaokeTyping`, `HKCU\Software\KaokeTyping`, Uninstall key `KaokeTyping`
  และค่า `KaokeServer` ใน `HKLM\...\CurrentVersion\Run` ถูกลบ
- [ ] `C:\Program Files\KaokeTyping` ถูกลบ (หรือหายไปหลัง restart)
- [ ] `C:\Windows\System32\kaoke*.dll` ถูกลบ (หรือหายไปหลัง restart)
- [ ] `%AppData%\KaokeTyping` **ยังอยู่** (ข้อมูลผู้ใช้ไม่ถูกลบ)
- [ ] หลัง restart: ไม่มี KaokeServer เริ่มเอง และไม่มีหน้าต่าง error ใด ๆ

## ผลการทดสอบ (กรอกแล้วแปะใน PR)

| ข้อ | Windows 10 x64 (build ...) | Windows 11 x64 (build ...) | หมายเหตุ |
| --- | --- | --- | --- |
| 0 SHA-256 และ Properties | | | |
| 1 SmartScreen | | | |
| 2 ติดตั้งปกติ, Win+Space ทันที, User Profile\lo | | | |
| 2 ไม่มีหน้าต่าง WinSparkle | | | |
| 3 Notepad / Chrome / Word / Sticky Notes | | | |
| 3 ฟอนต์ Phetsarath OT | | | |
| 4 อยู่ร่วมกับ Weasel, ถอนแล้ว Weasel และ `%AppData%\Rime` อยู่ครบ | | | |
| 5 อัปเกรด: คำที่เรียนรู้อยู่, ภาษาลาวกลับมา | | | |
| 6 `/S` exit 0 ไม่มีหน้าต่างค้าง | | | |
| 7 ถอนขณะใช้งาน: ไม่มี service/โปรเซส/รายการลาว | | | |
| 7 lo-LA ค้างใน `Get-WinUserLanguageList` หรือไม่ | | | |

แนบ log จาก `%TEMP%\rime.kaoke` ถ้าข้อใดไม่ผ่าน
