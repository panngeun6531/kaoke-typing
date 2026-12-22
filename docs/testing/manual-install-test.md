# ทดสอบตัวติดตั้ง Kaoke Typing ด้วยมือ

รายการนี้ใช้ตรวจตัวติดตั้งที่ CI สร้าง (`.github/workflows/build-installer.yml`)
บนเครื่องจริงหรือ VM ก่อนปล่อยเวอร์ชัน ทำครบทุกข้อบน **Windows 10** และ **Windows 11**
(x64 ทั้งคู่; ถ้ามีเครื่อง Windows 11 ARM64 หรือ Windows 10 32 บิต ให้ทำข้อ 1–3 เพิ่ม)
แล้วกรอกตารางผลท้ายไฟล์ลงใน PR และกรอกไฟล์ sign-off `docs/release/signoff/v<a.b.c>.md`
(คัดลอกจาก `docs/release/signoff/TEMPLATE.md`) job `release` จะไม่ปล่อยเวอร์ชันถ้าไม่มีไฟล์นี้ (O1)

**CI ตรวจบางข้อให้ด้วย:** job `install-smoke` ใน `.github/workflows/build-installer.yml`
(`tools/ci_install_smoke.ps1`) ติดตั้ง/อัปเกรด/ถอนแบบเงียบบน runner Windows Server 2022 x64 และ
Windows 11 ARM64 ทุก build ทั้งในฐานะ admin ของ runner และในฐานะ SYSTEM (scheduled task) ข้อที่มีป้าย
*(also covered by CI job `install-smoke`)* คือข้อที่ CI ตรวจเหมือนกัน **แต่ยังต้องทำด้วยมือ** เพราะ
runner ไม่ใช่เดสก์ท็อปจริง: ไม่มีคนพิมพ์ ไม่มีแอป Store ไม่มี Weasel และไม่ใช่ Windows 10/11 รุ่นผู้ใช้บนเครื่องจริง

ควรใช้ VM ที่ทำ snapshot ไว้ก่อนเริ่ม เพราะต้องติดตั้งและถอนหลายรอบ หัวข้อ 4
ต้องมี Weasel ตัวจริงติดตั้งอยู่ หัวข้อ 9 ต้องมีบัญชีผู้ใช้ local บัญชีที่สอง
(ผู้ใช้ทั่วไป ไม่ใช่ admin) บนเครื่องเดียวกัน และหัวข้อ 11 ต้องมีบัญชีผู้ใช้ทั่วไปหนึ่งบัญชี
กับบัญชี admin อีกบัญชีหนึ่ง และ Sysinternals PsExec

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
| Marker ของการติดตั้ง | `HKLM\SOFTWARE\WOW6432Node\KaokeTyping` (Windows 32 บิต: `HKLM\SOFTWARE\KaokeTyping`) ค่า `InstallId` |
| Marker รายการภาษาของผู้ใช้ | `HKCU\Software\KaokeTyping` ค่า `LanguageListInstallId` (KaokeServer เขียนหลังเพิ่ม Kaoke ลงรายการภาษาให้ผู้ใช้คนนั้นแล้ว ต้องเท่ากับ `InstallId`) |
| Log | `%TEMP%\rime.kaoke` (`KaokeServer.log`: เหตุผลที่ server ไม่เริ่ม/หยุด, FIELD-4) |

คำสั่ง PowerShell ที่ใช้บ่อย เปิด PowerShell **แบบปกติ (ไม่ใช่ Run as administrator)**
ในบัญชีที่ sign in อยู่ คำสั่ง 1) และ 2) อ่านค่าของ *ผู้ใช้ที่รันคำสั่ง* (HKCU และรายการภาษา)
ถ้ารันแบบ elevated ด้วยบัญชี admin อื่น (เช่น ผู้ใช้ทั่วไปที่ UAC ถามรหัส admin)
จะได้ค่าของบัญชี admin นั้นแทน ส่วนคำสั่ง 3) และ 4) ไม่ต้องใช้สิทธิ์ admin เช่นกัน:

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
  ต้องตรงกับบรรทัดใน `SHA256SUMS` *(also covered by CI job `install-smoke`)*
- [ ] คลิกขวาที่ไฟล์ → Properties → Details: Product name = Kaoke Typing, version ตรงกับชื่อไฟล์

## 1. คำเตือน SmartScreen

ตัวติดตั้งยังไม่ได้เซ็น Authenticode (ดู `docs/release/signpath.md`) Windows จึงเตือนครั้งแรก

- [ ] ดับเบิลคลิกตัวติดตั้ง จะเห็นหน้าต่างสีน้ำเงิน "Windows protected your PC"
- [ ] กด **More info** แล้วจะเห็น App: `kaoke-typing-<version>-installer.exe`, Publisher: Unknown publisher
- [ ] กด **Run anyway** แล้ว UAC ถามสิทธิ์ผู้ดูแลระบบ กด Yes
- [ ] จดไว้ว่าข้อความที่เห็นตรงกับที่เขียนในเอกสารสำหรับผู้ใช้หรือไม่

(ถ้าดาวน์โหลดผ่านเบราว์เซอร์ Edge/Chrome อาจเตือนก่อนอีกชั้น: เลือก Keep / Keep anyway)

## 2. ติดตั้งแบบปกติ (Review Focus 3)

ข้อนี้ทำในบัญชี **admin** ที่ sign in อยู่ (UAC ถามแค่ Yes/No) กรณีผู้ใช้ทั่วไปที่ admin
คนอื่นใส่รหัสให้ อยู่ในข้อ 11

- [ ] ติดตั้งแบบปกติ: Welcome → Install → Finish ไม่มีหน้าเลือกโฟลเดอร์
- [ ] KaokeSetup อาจถามโฟลเดอร์ข้อมูลผู้ใช้: ใช้ค่าเริ่มต้น (`%AppData%\KaokeTyping`)
- [ ] ระหว่างติดตั้ง (ติดตั้งครั้งแรกเท่านั้น) มีกล่องข้อความของ KaokeSetup หัวข้อ **Setup**
  ข้อความ **"Installation completed"** ขึ้นมาหนึ่งครั้ง ตัวติดตั้งรอจนกด OK เป็นเรื่องปกติ
  (ติดตั้งแบบเงียบ อัปเกรด และกรณีข้อ 11 ต้องไม่มีกล่องนี้)
- [ ] ติดตั้งเสร็จโดยไม่มีข้อความผิดพลาด และ **ไม่มีหน้าต่าง error ของ WinSparkle**
  (ตอนนี้ `EdDSAPub` ใน `WeaselServer.rc` ยังเป็น placeholder: KaokeServer ต้องเริ่มได้เงียบ ๆ)
- [ ] `Get-Process KaokeServer` เจอโปรเซส และมีไอคอนในถาด (tray)
- [ ] Task Manager → Details (เปิดคอลัมน์ **Elevated** และ **User name**): `KaokeServer.exe`
  เป็น Elevated = **No** และ User name เป็นบัญชีที่ sign in อยู่ (ตัวติดตั้งเริ่ม server ผ่าน
  explorer.exe จึงไม่ elevated)
- [ ] `HKCU\Software\KaokeTyping` มีค่า `LanguageListInstallId` เท่ากับ `InstallId` ใน HKLM
- [ ] **ทันทีหลังติดตั้ง** (ไม่ต้อง sign out หรือ restart) กด **Win+Space** แล้วเห็น
  "ລາວ" พร้อม "Kaoke Typing"
- [ ] `Get-WinUserLanguageList` มี `LanguageTag : lo` และ `InputMethodTips` มี
  `0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}{3B20938B-F624-47A1-B56B-490C9ADEAEB4}`
- [ ] `HKCU\Control Panel\International\User Profile\lo` มีค่าชื่อ
  `0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}{3B20938B-F624-47A1-B56B-490C9ADEAEB4}` *(also covered by CI job `install-smoke`)*
- [ ] Settings → Time & language → Language & region: ลาว มีแป้น Kaoke Typing
- [ ] ไฟล์ใน `C:\Program Files\KaokeTyping`: `KaokeServer.exe`, `KaokeDeployer.exe`,
  `KaokeSetup.exe`, `rime.dll`, `WinSparkle.dll`, `kaoke*.dll`, `uninstall.exe`, `data\`
  และ **ไม่มี** `*.ime`, `curl.exe`, `7z.exe`, `rime-install.bat`, `data\opencc`, `data\preview` *(also covered by CI job `install-smoke`)*
- [ ] DLL ในโฟลเดอร์ระบบ: Windows x64 มี `System32\kaoke.dll` (ตัว x64) และ
  `SysWOW64\kaoke.dll` (ตัว x86); Windows ARM64 มี `System32\kaoke.dll` (ตัว redirect ARM64X),
  `System32\kaokex64.dll`, `System32\kaokeARM64.dll` และ `SysArm32\kaoke.dll` (ถ้า Windows
  ยังรองรับ ARM32); Windows 32 บิตมีแค่ `System32\kaoke.dll` *(also covered by CI job `install-smoke`)*
- [ ] TSF: `HKLM\SOFTWARE\Microsoft\CTF\TIP\{BCE10CA4-…}\LanguageProfile\0x00000454\{3B20938B-…}`
  มีค่า `SubstituteLayout` = `0x04090409` (แป้น US, FIELD-1) และ
  `HKLM\SOFTWARE\Classes\CLSID\{BCE10CA4-…}\InprocServer32` (และ `WOW6432Node`) ชี้ไปที่ไฟล์ที่มีอยู่จริง *(also covered by CI job `install-smoke`)*
  (CI ตรวจแค่ว่าลงทะเบียน substitute ไว้ การพิมพ์จริงตามข้อ 3 ยังต้องทำด้วยมือ)
- [ ] `%AppData%\KaokeTyping` ถูกสร้าง มี `build\lao_karaoke.prism.bin` (deploy สำเร็จ)
- [ ] Update check อัตโนมัติปิดอยู่: `HKCU\Software\KaokeTyping\Updates` ไม่มี
  `CheckForUpdates` = 1 และไม่มีหน้าต่าง "check for updates automatically?"

## 3. พิมพ์ภาษาลาว

**FIELD-1 (ต้องผ่านก่อนข้ออื่น):** รอบก่อนบนเครื่องผู้ใช้ พิมพ์ `sabaidi` แล้วได้ ຫັ້ຣກຣ
(ตัวอักษรตามแป้นพิมพ์ลาว) ไม่มีกล่องตัวเลือก และโหมดอังกฤษก็ออกเป็นตัวลาว ตอนนี้ profile
ของ Kaoke ใช้แป้น US เป็น substitute layout

- [ ] เลือก ລາວ / Kaoke Typing ใน Notepad แล้วพิมพ์ `sabaidi`: **กล่องตัวเลือกขึ้น และ
  ສະບາຍດີ เป็นตัวแรก** ระหว่างพิมพ์ preedit เป็น `sabaidi` (อักษรละติน) ไม่ใช่ตัวลาวจากแป้นลาว
  กด Space ได้ ສະບາຍດີ
- [ ] กด **Shift** หนึ่งครั้ง (สลับเป็นโหมด ABC/อังกฤษ ไอคอนเปลี่ยน) แล้วพิมพ์ `hello`
  ต้องได้ `hello` ตรงตัว (ไม่ใช่ตัวลาว) กด Shift อีกครั้งแล้วพิมพ์ `sabaidi` ได้กล่องตัวเลือกอีก
- [ ] ในโหมด ABC พิมพ์ `Hello, World! 123 [;'/]` ได้ตรงตัว (ตัวพิมพ์ใหญ่และเครื่องหมายตามแป้น US)
- [ ] ทำซ้ำสองข้อแรกใน Word
- [ ] (ถ้าข้อแรกไม่ผ่าน) จดผลของคำสั่งนี้ใน PowerShell ปกติแล้วแนบมา:
  `Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\CTF\TIP\{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}\LanguageProfile\0x00000454\{3B20938B-F624-47A1-B56B-490C9ADEAEB4}'`
  (ควรมีค่า substitute layout `0x04090409`) และ `Get-WinUserLanguageList`

ในแต่ละแอป เลือก ລາວ / Kaoke Typing แล้วพิมพ์ `sabaidi`:

| แอป | ผลที่ต้องได้ |
| --- | --- |
| Notepad | กล่องตัวเลือกแสดง ສະບາຍດີ เป็นตัวแรก กด Space ได้ ສະບາຍດີ |
| Chrome (ช่องค้นหาหรือ textarea) | เหมือนกัน |
| Word | เหมือนกัน |
| แอป Store (Sticky Notes) | เหมือนกัน |

- [ ] กล่องตัวเลือกใช้ฟอนต์ **Phetsarath OT** (ถ้าติดตั้งฟอนต์นี้ไว้; ถ้าไม่มี ใช้ Leelawadee UI
  แล้ว Lao UI บน Windows รุ่นเก่า)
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
- [ ] จดผล `Get-WinUserLanguageList` (ลำดับภาษา) และค่า `InstallId` ก่อนอัปเกรด
- [ ] ติดตั้งรุ่นใหม่ทับ (ขณะ KaokeServer กำลังทำงาน) ติดตั้งเสร็จโดยไม่มี error
  ขอ restart **เฉพาะเมื่อ** มีโปรแกรมโหลด `kaoke.dll` อยู่ (มี `kaoke*.dll.old.*` ใน `System32`/`SysWOW64`)
  ถ้าไม่มีโปรแกรมใดใช้ Kaoke อยู่ต้องไม่ขอ restart (I5) ตอบตามที่ต้องการ
- [ ] ระหว่างอัปเกรด **ไม่มี** หน้าต่างเลือกโฟลเดอร์ของ KaokeSetup และไม่มีกล่อง
  "Installation completed" (อัปเกรดใช้ `KaokeSetup.exe /s` ไม่ถอน `/u` ก่อน)
- [ ] `%AppData%\KaokeTyping` ยังอยู่ครบ และ **คำที่เรียนรู้ยังขึ้นเป็นตัวแรก**
- [ ] Kaoke ยังอยู่ใน Win+Space และ `Get-WinUserLanguageList` **ลำดับภาษาไม่เปลี่ยน**
  (ไม่ถูกถอนออกแล้วใส่ใหม่) และ `InstallId` เท่าเดิม (`InstallId` เท่าเดิม: *(also covered by CI job `install-smoke`)*)
- [ ] หลัง restart (ถ้าขอ): `C:\Windows\System32\kaoke.dll` เป็นรุ่นใหม่ (Properties → Details)
  และไม่มีไฟล์ `kaoke.dll.old.*` ค้าง
- [ ] พิมพ์ตามข้อ 3 (FIELD-1) ได้หลังอัปเกรด
- [ ] (ถ้าทำได้) ก่อนอัปเกรด ลบ Kaoke ออกจากรายการภาษาเอง (Settings → Language → ລາວ →
  Keyboards → Remove) แล้วอัปเกรด: Kaoke **ต้องไม่ถูกเพิ่มกลับ** ในรายการภาษา
- [ ] เมนู Programs and Features มี Kaoke Typing รายการเดียว version เป็นรุ่นใหม่

## 6. ติดตั้งแบบเงียบ `/S` (Review Focus 4)

เริ่มจากเครื่องที่ยังไม่มี Kaoke Typing:

```powershell
$p = Start-Process .\kaoke-typing-<version>-installer.exe -ArgumentList '/S' -Verb RunAs -Wait -PassThru
$p.ExitCode   # ต้องเป็น 0
```

- [ ] exit code = 0 (ติดตั้งแบบเงียบทับของเดิม = อัปเกรด ได้ **0** ถ้าไม่มีโปรแกรมใดโหลด `kaoke.dll`
  อยู่ และได้ **3010** (ติดตั้งสำเร็จแต่ต้อง restart เพื่อแทน DLL ที่ถูกโหลดอยู่) เฉพาะเมื่อมี เช่น
  เปิด Notepad ที่เลือก Kaoke ค้างไว้ระหว่างอัปเกรด, I5) *(also covered by CI job `install-smoke`)*
- [ ] **ไม่มีหน้าต่างใดค้างหรือเด้งขึ้น** ระหว่างและหลังติดตั้ง (ไม่มีกล่องของ KaokeSetup,
  ไม่มี message box, ไม่มีหน้าต่าง WinSparkle จาก placeholder key)
- [ ] `Get-Process KaokeServer` เจอ, Win+Space เห็น ລາວ / Kaoke Typing, พิมพ์ `sabaidi` ได้
- [ ] ค่าใน `Get-WinUserLanguageList` และ `User Profile\lo` เหมือนข้อ 2
- [ ] ถอนแบบเงียบ: `Start-Process 'C:\Program Files\KaokeTyping\uninstall.exe' -ArgumentList '/S' -Wait`
  (uninstaller ของ NSIS คัดลอกตัวเองไป %TEMP% แล้วคืนค่าทันที รอสัก 10 วินาทีก่อนตรวจ)
  แล้วตรวจตามข้อ 7 *(also covered by CI job `install-smoke`)*

## 7. ถอนการติดตั้งขณะใช้งาน (Review Focus 5)

- [ ] เปิด Notepad เลือก Kaoke Typing พิมพ์ค้างไว้ (มีกล่องตัวเลือกเปิดอยู่)
- [ ] ถอนผ่าน Settings → Apps → Kaoke Typing → Uninstall
- [ ] ถอนเสร็จโดยไม่มี error (อาจขอ restart เพราะ `kaoke.dll` ยังถูก Notepad โหลดอยู่)
- [ ] `Get-Process KaokeServer` ไม่เจอ และไม่ถูกเปิดขึ้นใหม่หลังสลับแอปไปมา
- [ ] `Get-Service KaokeTypingInputService` ไม่เจอ
- [ ] Win+Space ไม่มี Kaoke Typing อีก (ถ้าต้องปิด Notepad หรือ sign out ก่อน ให้จดไว้)
- [ ] `HKCU\Control Panel\International\User Profile\lo` ไม่มีค่า `0454:{BCE10CA4-…}{3B20938B-…}` *(also covered by CI job `install-smoke`)*
- [ ] **จดผล:** `Get-WinUserLanguageList` หลังถอนยังมี `lo` (ລາວ) ค้างอยู่หรือไม่
  ถ้ามี `InputMethodTips` ว่างหรือเหลือแป้นอื่น
- [ ] `Test-Path 'HKLM:\SOFTWARE\Microsoft\CTF\TIP\{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}'` = False
- [ ] **FIELD-3: ไม่มี registration ค้าง** (รันใน PowerShell ธรรมดา อ่านอย่างเดียว) ทุกบรรทัดต้องเป็น `False` *(also covered by CI job `install-smoke`)*:

  ```powershell
  $g = '{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}'
  Test-Path "HKLM:\SOFTWARE\Microsoft\CTF\TIP\$g"
  Test-Path "HKLM:\SOFTWARE\WOW6432Node\Microsoft\CTF\TIP\$g"
  Test-Path "HKLM:\SOFTWARE\Classes\CLSID\$g"
  Test-Path "HKLM:\SOFTWARE\Classes\WOW6432Node\CLSID\$g"
  ```

- [ ] **FIELD-3: ไม่มีไฟล์ค้าง** หลัง restart (ถ้าถอนขอ restart) คำสั่งนี้ต้องไม่แสดงอะไรเลย
  (CI ตรวจก่อน restart: ไฟล์ที่เหลือต้องอยู่ใน `PendingFileRenameOperations` และ exit code ต้องเป็น 3010) *(also covered by CI job `install-smoke`)*
  (รวม `kaoke.dll.old.0`, `.old.1`, … จากการติดตั้งหรืออัปเกรดครั้งก่อน):
  `Get-ChildItem C:\Windows\System32\kaoke*.dll*, C:\Windows\SysWOW64\kaoke*.dll* -Force -ErrorAction SilentlyContinue`
  ถ้ายังไม่ได้ restart แล้วเห็น `.old.N` ให้จดไว้ แล้วตรวจซ้ำหลัง restart (ไฟล์ที่ยังถูกโหลดอยู่จะถูกลบตอน restart)
- [ ] ในหน้าต่างถอน กด **Show details** ต้องมีบรรทัด `KaokeSetup.exe /u exit code: 0`
  ถ้าเป็น `WARNING: KaokeSetup.exe /u exit code: …` ให้จดตัวเลข แล้วยังต้องตรวจ 2 ข้อบนว่าผ่าน
  (KaokeSetup ลบ key ของเราเองแล้วถึงแม้ regsvr32 /u จะล้มเหลว)
- [ ] `HKLM\SOFTWARE\KaokeTyping`, `HKCU\Software\KaokeTyping`, Uninstall key `KaokeTyping`
  และค่า `KaokeServer` ใน `HKLM\...\CurrentVersion\Run` ถูกลบ *(also covered by CI job `install-smoke`)*
- [ ] `C:\Program Files\KaokeTyping` ถูกลบ (หรือหายไปหลัง restart) *(also covered by CI job `install-smoke`)*
- [ ] `C:\Windows\System32\kaoke*.dll` ถูกลบ (หรือหายไปหลัง restart) *(also covered by CI job `install-smoke`)*
- [ ] `%AppData%\KaokeTyping` **ยังอยู่** (ข้อมูลผู้ใช้ไม่ถูกลบ) *(also covered by CI job `install-smoke`)*
- [ ] หลัง restart: ไม่มี KaokeServer เริ่มเอง และไม่มีหน้าต่าง error ใด ๆ

## 8. แอป UWP/Store และแอปสิทธิ์ต่ำยังพิมพ์ได้ (Task 8)

Task 8 เปลี่ยนสิทธิ์ของ named pipe ระหว่าง `kaoke*.dll` (โหลดในทุกแอป) กับ KaokeServer
ให้เหลือเฉพาะผู้ใช้คนนั้น และให้ client ตรวจเจ้าของ pipe ก่อนใช้ แอป Store รันใน
AppContainer ซึ่งมีสิทธิ์น้อยกว่าแอปปกติ ข้อนี้พิสูจน์ว่ายังใช้ได้ (CI พิสูจน์ไม่ได้ เพราะแค่ compile)

ทำหลังติดตั้งแบบปกติ (ข้อ 2) ตัวติดตั้งเริ่ม KaokeServer แบบ**ไม่** elevated แล้ว (fix wave)
ตั้งแต่ Pass B (L1) KaokeServer ไม่ทำงานแบบ elevated อีกแล้ว: ถ้าเริ่มแบบ elevated มันจะเริ่มตัวเอง
ใหม่ผ่าน Explorer แบบไม่ elevated แล้วออก ทดสอบดังนี้: ใน PowerShell แบบ **Run as administrator**
(บัญชีเดียวกับที่ sign in อยู่) รัน `& 'C:\Program Files\KaokeTyping\KaokeServer.exe'`

- [ ] Task Manager → Details → คลิกขวาหัวคอลัมน์ → Select columns → เปิด **Elevated**
  หลังเริ่มจาก PowerShell admin ราว 5 วินาที มี `KaokeServer.exe` **ตัวเดียว** และ Elevated = **No**
  (ตัวที่ elevated เริ่มตัวใหม่ผ่าน Explorer แล้วออกเอง ตัวใหม่ขอให้ตัวเดิมออกแล้วทำงานแทน)
- [ ] เลือก ລາວ / Kaoke Typing แล้วพิมพ์ `sabaidi` ได้ ສະບາຍດີ ในแอปต่อไปนี้:
  - [ ] Sticky Notes (แอป Store)
  - [ ] ช่องค้นหาใน Microsoft Store
  - [ ] ช่องค้นหาของ Start menu / Windows Search
  - [ ] Notepad ที่เปิดแบบ **Run as administrator** (client elevated)
  - [ ] Notepad แบบปกติ
- [ ] sign out แล้ว sign in ใหม่ (KaokeServer เริ่มใหม่แบบไม่ elevated จาก Run key)
  จด Elevated อีกครั้ง แล้วพิมพ์ในแอปทั้งหมดข้างบนซ้ำ ต้องได้ผลเหมือนกัน
- [ ] (ถ้าทำได้) แอปสิทธิ์ต่ำ (low integrity) ขณะที่ KaokeServer ทำงานอยู่แล้ว (กรณีที่แอป
  low integrity เปิดก่อน server อยู่ในข้อ 13D): คัดลอก `C:\Windows\System32\notepad.exe`
  ไปไว้ใน `C:\lowtest\` แล้วรันใน PowerShell แบบ admin:
  `icacls C:\lowtest\notepad.exe /setintegritylevel Low` จากนั้นเปิด `C:\lowtest\notepad.exe`
  แบบปกติ ตรวจใน Process Explorer หรือ Task Manager (คอลัมน์ Integrity level ถ้ามี)
  ว่าเป็น Low แล้วพิมพ์ `sabaidi` ต้องได้ ສະບາຍດີ (ถ้ามันเปิด Notepad แบบใหม่จาก Store แทน
  ให้จดไว้และข้าม)
- [ ] ระหว่างทดสอบ ไม่มีแอปค้าง (ถ้า IME เชื่อมต่อไม่ได้ แอปอาจหน่วงได้ไม่เกินราว 5 วินาที
  ต่อการกดแป้นหนึ่งครั้ง รวมการเชื่อมต่อใหม่แล้ว ถ้าค้างนานกว่านั้นถือว่าไม่ผ่าน)

ถ้าแอป Store พิมพ์ไม่ได้แต่ Notepad พิมพ์ได้ แปลว่าการตรวจเจ้าของ pipe หรือ ACE `AC`
ใช้ไม่ได้ใน AppContainer: ห้ามออก release และแจ้ง controller พร้อมผลข้อ 9 ขั้นที่ 1 (ชื่อ pipe และ SDDL)

## 9. บัญชีที่สองบนเครื่องเดียวกันเชื่อมต่อ pipe ไม่ได้ (Task 8)

ใช้ **Windows PowerShell 5.1** (`powershell.exe` ไม่ใช่ `pwsh`) เพราะคำสั่งสร้าง pipe
ข้างล่างใช้ .NET Framework ให้บัญชีหลักที่ติดตั้ง Kaoke Typing คือ **A** และบัญชีที่สอง
(ผู้ใช้ทั่วไป) คือ **B** เช่น สร้างด้วย PowerShell แบบ admin:
`net user kaoketest2 <รหัสผ่าน> /add`

1. **หาชื่อ pipe** (ใน session ของ A, PowerShell ปกติ ขณะ KaokeServer ทำงาน):

   ```powershell
   Get-ChildItem \\.\pipe\ | Where-Object Name -like 'KaokeTypingNamedPipe_*' | Select-Object -ExpandProperty Name
   whoami /user        # SID ของ A
   (Get-Process -Id $PID).SessionId
   ```

   - [ ] มีชื่อเดียว รูป `KaokeTypingNamedPipe_<SID ของ A>_<session id>` ตรงกับสองค่าข้างบน
   - [ ] **ไม่มี** pipe ชื่อเก่า `\\.\pipe\<ชื่อผู้ใช้>\KaokeTypingNamedPipe`
   - [ ] (ถ้าคำสั่งใช้ได้) `(Get-Acl "\\.\pipe\<ชื่อ pipe>").Sddl` ขึ้นต้นด้วย `O:<SID ของ A>`
     มี `(A;;FA;;;SY)`, `(A;;FA;;;<SID ของ A>)`, `(A;;0x12018b;;;AC)` (AC **ไม่ใช่** `FA`)
     และ **ไม่มี** `WD` (Everyone)

2. **B เชื่อมต่อ pipe ของ A ไม่ได้** ขณะ KaokeServer ของ A ทำงาน ในหน้าต่างของ A เปิด
   PowerShell เป็น B: `runas /user:kaoketest2 powershell.exe` (ทำซ้ำอีกรอบแบบสลับผู้ใช้:
   Start → ชื่อผู้ใช้ → Switch user → sign in เป็น B ขณะ A ยัง sign in อยู่) แล้วรัน:

   ```powershell
   $name = 'KaokeTypingNamedPipe_<SID ของ A>_<session id>'   # จากขั้นที่ 1 ไม่ต้องมี \\.\pipe\
   function Show-Error($err) { $e = $err.Exception; while ($e.InnerException) { $e = $e.InnerException }; "$($e.GetType().FullName): $($e.Message)" }
   $c = New-Object System.IO.Pipes.NamedPipeClientStream('.', $name, [System.IO.Pipes.PipeDirection]::InOut)
   try { $c.Connect(3000); 'CONNECTED: ไม่ผ่าน' } catch { Show-Error $_ } finally { $c.Dispose() }
   # B สร้าง instance เพิ่มให้ pipe ของ A ก็ไม่ได้:
   try { $s = New-Object System.IO.Pipes.NamedPipeServerStream($name, 'InOut', -1, 'Message'); 'CREATED: ไม่ผ่าน'; $s.Dispose() }
   catch { Show-Error $_ }
   ```

   - [ ] การเชื่อมต่อได้ `System.UnauthorizedAccessException` (Access to the path is denied)
     ไม่ใช่ `CONNECTED` และไม่ใช่ timeout
   - [ ] การสร้าง instance ได้ `System.UnauthorizedAccessException` ไม่ใช่ `CREATED`

3. **B แย่งชื่อไว้ก่อน (squatting) ตอน KaokeServer ของ A ไม่ทำงาน**
   1. ใน session ของ A: `& 'C:\Program Files\KaokeTyping\KaokeServer.exe' /q`
      แล้ว `Get-Process KaokeServer` ต้องไม่เจอ และคำสั่งในขั้นที่ 1 ไม่เจอ pipe
   2. ใน PowerShell ของ B (runas หรือ session ของ B) สร้าง pipe ชื่อเดียวกันที่ให้
      Everyone เข้าได้ (กรณีที่อันตรายที่สุด) แล้วรับการเชื่อมต่อไปเรื่อย ๆ (หยุดด้วย Ctrl+C)
      สคริปต์สร้าง instance ถัดไปก่อนปิดอันเดิม ชื่อจึงไม่ว่างระหว่างรอบ:

      ```powershell
      $name = 'KaokeTypingNamedPipe_<SID ของ A>_<session id>'
      $ps = New-Object System.IO.Pipes.PipeSecurity
      $everyone = New-Object System.Security.Principal.SecurityIdentifier([System.Security.Principal.WellKnownSidType]::WorldSid, $null)
      $ps.AddAccessRule((New-Object System.IO.Pipes.PipeAccessRule($everyone, 'FullControl', 'Allow')))
      function New-Squat { New-Object System.IO.Pipes.NamedPipeServerStream($name, 'InOut', -1, 'Message', 'None', 4096, 4096, $ps) }
      $s = New-Squat
      while ($true) {
        'waiting'; $s.WaitForConnection(); "client connected $(Get-Date -Format T)"
        $next = New-Squat
        $buf = New-Object byte[] 4096
        try { $n = $s.Read($buf, 0, $buf.Length); "read $n bytes" } catch { $_.Exception.Message }
        $s.Dispose(); $s = $next
      }
      ```

   3. ใน session ของ A เริ่ม `& 'C:\Program Files\KaokeTyping\KaokeServer.exe'`
      - [ ] KaokeServer ออกเองภายในไม่กี่วินาที (`Get-Process KaokeServer` ไม่เจอ) ไม่มีไอคอนในถาด
        (ถ้ามี Sysinternals DebugView จะเห็นบรรทัด
        `KaokeServer: the existing IPC pipe is not this user's (owner or DACL). Not serving.`
        หรือ `KaokeServer: another process holds the IPC pipe name. Not serving.`)
      - [ ] หน้าต่างของ B ขึ้น `client connected` หนึ่งครั้ง (KaokeServer ลองเชื่อมต่อเพื่อดูว่ามี
        server เก่าทำงานอยู่หรือไม่) ตามด้วย `read 0 bytes` หรือ error เรื่อง pipe ถูกปิด
   4. ใน session ของ A เปิด Notepad เลือก Kaoke Typing แล้วพิมพ์ `sabaidi`
      - [ ] IME ไม่ทำงาน (ไม่มีกล่องตัวเลือก) และ Notepad ไม่ค้างเกินราว 5 วินาที
      - [ ] หน้าต่างของ B อาจขึ้น `client connected` แต่ทุกครั้งต้องตามด้วย `read 0 bytes`
        หรือ error เรื่อง pipe ถูกปิด **ห้ามได้จำนวนไบต์มากกว่า 0** (แปลว่าข้อมูลจาก IME ไปถึง B)
      - [ ] สลับไปแอปอื่น (Sticky Notes, Word) แล้วกลับมาพิมพ์อีกหลายครั้ง ผลต้องเหมือนเดิมทุกครั้ง
   5. ปิด PowerShell ของ B (ชื่อ pipe จะว่าง) แล้วใน session ของ A เริ่ม KaokeServer
      ใหม่ (หรือ sign out / sign in) และพิมพ์ใน Notepad ได้ตามปกติ

4. **สองบัญชีใช้พร้อมกันได้**: sign in ทั้ง A และ B (สลับผู้ใช้) KaokeServer ของแต่ละคน
   ทำงานแยกกัน
   - [ ] ในแต่ละ session `Get-ChildItem \\.\pipe\ | Where-Object Name -like 'KaokeTypingNamedPipe_*'`
     เห็นสองชื่อ ต่างกันที่ SID (คนละ session id ด้วย)
   - [ ] ทั้ง A และ B พิมพ์ `sabaidi` ใน Notepad ของตัวเองได้ และกล่องตัวเลือกขึ้นใน session
     ของตัวเองเท่านั้น

## 10. รีสตาร์ต KaokeServer ขณะแอปยังใช้ IME อยู่ (Task 8 fix round 1)

แอปที่เคยใช้ IME ถือ handle ของ pipe ค้างไว้จนกว่าจะพิมพ์ครั้งถัดไป ชื่อ pipe จึงยังอยู่หลัง
KaokeServer ตัวเก่าออก KaokeServer ตัวใหม่ต้องเข้าร่วม pipe เดิมนั้นได้ (เพราะเป็นของผู้ใช้คนเดียวกัน
และ DACL ตรงกัน) ไม่ใช่ออกไปเฉย ๆ

1. เปิด Notepad และ Sticky Notes เลือก Kaoke Typing พิมพ์ `sabaidi` ในทั้งสองแอปจนได้
   ສະບາຍດີ แล้ว **เปิดทั้งสองแอปค้างไว้** ห้ามพิมพ์ในขั้นที่ 2
2. รีสตาร์ตด้วยคำสั่ง (PowerShell ปกติ):

   ```powershell
   & 'C:\Program Files\KaokeTyping\KaokeServer.exe' /q
   Start-Sleep 3; Get-Process KaokeServer -ErrorAction SilentlyContinue   # ต้องไม่เจอ
   & 'C:\Program Files\KaokeTyping\KaokeServer.exe'
   Start-Sleep 15; Get-Process KaokeServer                                 # ต้องเจอ
   ```

   - [ ] หลัง 15 วินาที `KaokeServer` ยังทำงานอยู่ มีไอคอนในถาด (ตรวจซ้ำอีกครั้งหลัง 1 นาที)
   - [ ] (ถ้ามี DebugView) เห็น `KaokeServer: joined the IPC pipe left by the previous KaokeServer (error 5)`
     ได้ ถือว่าปกติ ห้ามเห็น `Not serving`
3. กลับไปพิมพ์ `sabaidi` ใน **Notepad ตัวเดิม** และ **Sticky Notes ตัวเดิม**
   - [ ] ได้ ສະບາຍດີ (ตัวอักษรแรกหลังรีสตาร์ตอาจหายหรือช้าเล็กน้อย จดไว้ถ้าเกิด)
4. ทำซ้ำขั้น 1–3 แต่รีสตาร์ตด้วย **KaokeSetup modify**: เปิด
   `C:\Program Files\KaokeTyping\KaokeSetup.exe` (ไม่ใส่ argument) กด Yes ที่ UAC
   แล้วกดตกลงในหน้าต่างตั้งค่าโดยไม่ต้องเปลี่ยนอะไร (KaokeSetup เรียก `KaokeServer.exe /restart`
   ตัวที่ถูกเรียกแบบ elevated ส่งต่อตัวเองพร้อม `/restart` ให้ shell เริ่มแบบ**ไม่** elevated แล้วตัวใหม่
   ขอให้ตัวเดิมออกเอง; ตั้งแต่ FIELD-4 การเริ่มแบบไม่มี argument ไม่แทนที่ server ที่ทำงานอยู่)
   - [ ] มีกล่องข้อความหัวข้อ **"Modified successfully"** ข้อความ
     **"Modified the user folder location successfully"** กด OK
   - [ ] KaokeServer ยังทำงานหลัง 15 วินาทีและหลัง 1 นาที และ Elevated = **No**
   - [ ] Notepad และ Sticky Notes ตัวเดิมพิมพ์ ສະບາຍດີ ได้
5. (ถ้ามีเวลา) ทำซ้ำโดยติดตั้งรุ่นเดียวกันทับ (ข้อ 5) ขณะ Notepad เปิดค้างและเคยพิมพ์แล้ว
   - [ ] หลังติดตั้งเสร็จ KaokeServer ทำงานอยู่ และ Notepad ตัวเดิมพิมพ์ได้

ใช้ตัวติดตั้งจาก build ที่มี Task 8 fix round 1 ขึ้นไปทั้งสองฝั่ง (build ก่อนหน้านั้นมี DACL
ต่างกัน KaokeServer ใหม่จึงไม่เข้าร่วม pipe เดิมโดยเจตนา)

## 11. ติดตั้งโดยบัญชีที่ไม่ใช่ผู้ใช้หน้าจอ: SYSTEM และ admin คนอื่น (fix wave I1/I2)

ตัวติดตั้งทำงานแบบ elevated แต่บัญชีที่ elevated อาจไม่ใช่ผู้ใช้ที่นั่งหน้าจอ ตอนนี้ตัวติดตั้งทำแค่งาน
ระดับเครื่อง ส่วนงานของผู้ใช้ (รายการภาษา, deploy, KaokeServer) เป็นของผู้ใช้หน้าจอเสมอ เริ่มจาก
snapshot ที่ยังไม่มี Kaoke Typing ทุกกรณี

**A. Over-the-shoulder:** sign in เป็นผู้ใช้ทั่วไป **U** (ไม่ใช่ admin) ดับเบิลคลิกตัวติดตั้ง
UAC ถามรหัส ใส่บัญชี admin อีกบัญชี **X**

- [ ] ติดตั้งเสร็จ **ไม่มี** หน้าต่างเลือกโฟลเดอร์และไม่มีกล่อง "Installation completed"
- [ ] Task Manager → Details: มี `KaokeServer.exe` **ตัวเดียว** User name = **U**, Elevated = No
  (ห้ามมีตัวที่เป็นของ X)
- [ ] ใน PowerShell ปกติของ U: `Get-WinUserLanguageList` มี `0454:{BCE10CA4-…}{3B20938B-…}`
  (ภายในไม่กี่วินาทีหลังติดตั้ง; KaokeServer ของ U เพิ่มให้) และ `HKCU\Software\KaokeTyping`
  มี `LanguageListInstallId`
- [ ] พิมพ์ตามข้อ 3 (FIELD-1) ได้ใน Notepad ของ U
- [ ] `%AppData%\KaokeTyping` ของ U มี `build\lao_karaoke.prism.bin` (KaokeServer deploy เอง
  อาจใช้เวลาสักครู่)
- [ ] ของ X ไม่ถูกแตะ: sign in เป็น X (หรือ `runas /user:X powershell`) แล้ว
  `Get-WinUserLanguageList` ของ X **ไม่มี** Kaoke และ `C:\Users\X\AppData\Roaming\KaokeTyping`
  ไม่มี (หรือไม่มี `build\`)

**B. SYSTEM (`/S` แบบ deployment tool):** sign in เป็นผู้ใช้ U ในอีกหน้าต่าง เปิด PowerShell
แบบ admin แล้วรันด้วย PsExec ในฐานะ SYSTEM ใน session 0 (ไม่มีผู้ใช้หน้าจอ):

```powershell
psexec -accepteula -s C:\path\kaoke-typing-<version>-installer.exe /S
$LASTEXITCODE   # ต้องเป็น 0
```

- [ ] exit code = 0 ไม่มีหน้าต่างใดเด้ง *(also covered by CI job `install-smoke`)*
- [ ] **ไม่มี** `KaokeServer.exe` ที่ User name = SYSTEM (ตัวติดตั้งไม่เริ่ม server เมื่อไม่มีผู้ใช้หน้าจอ
  และ KaokeServer ปฏิเสธการทำงานเป็น SYSTEM)
- [ ] ใน session ของ U: เลือก Kaoke Typing (ถ้ายังไม่มีใน Win+Space ให้ sign out / sign in ก่อน)
  แล้วพิมพ์ใน Notepad: KaokeServer ของ U เริ่มเอง (Run key หรือ `start_service.bat`),
  User name = U, Elevated = No และพิมพ์ตามข้อ 3 ได้
- [ ] หลัง sign in ใหม่ `Get-WinUserLanguageList` ของ U มี Kaoke และมี `LanguageListInstallId`
- [ ] `C:\Windows\System32\config\systemprofile\AppData\Roaming\KaokeTyping` ไม่มี *(also covered by CI job `install-smoke`)*
- [ ] ทำซ้ำด้วย `psexec -s -i <session ของ U> ...installer.exe /S` (SYSTEM แต่อยู่ใน session ของ U):
  ผลต้องเหมือนกัน (ไม่มี KaokeServer ของ SYSTEM)
- [ ] อัปเกรดแบบเงียบเป็น SYSTEM ทับของเดิม: exit code = **0** (หรือ **3010** เฉพาะเมื่อมีโปรแกรมโหลด
  `kaoke.dll` อยู่ เช่น U เปิด Notepad ที่เลือก Kaoke ไว้, I5) *(also covered by CI job `install-smoke`)*
- [ ] ถอนแบบเงียบเป็น SYSTEM (`psexec -s ... uninstall.exe /S`): ตรวจตามข้อ 7 *(also covered by CI job `install-smoke`)*

**C. ผู้ใช้ลบ Kaoke ออกจากรายการภาษาเอง:** หลังข้อ A ใน session ของ U ลบ Kaoke ออก
(Settings → Language → ລາວ → Keyboards → Remove) แล้ว sign out / sign in

- [ ] Kaoke **ไม่ถูกเพิ่มกลับ** (KaokeServer เพิ่มให้ครั้งเดียวต่อการติดตั้งหนึ่งครั้ง)

## 12. Start menu search ไม่ล่มเมื่อ KaokeServer หยุดหรือรีสตาร์ต (FIELD-2)

ผลภาคสนามครั้งที่ 2: `SearchHost.exe` (ช่องค้นหาของ Start menu เป็นแอป AppContainer ที่ตรวจ
handle แบบเข้มงวด) ล่มด้วย `0xC0000008` แล้ว `0xC000041D` ไม่กี่นาทีหลังติดตั้ง สาเหตุคือ
`kaoke.dll` เขียนลง pipe handle ที่เพิ่งปิดไป เมื่อการเขียนครั้งแรกล้มเหลวเพราะ KaokeServer
ตัวเดิมหยุดไป ข้อนี้ทำให้เกิดสถานการณ์เดียวกันซ้ำ ทำบน build ใหม่หลังติดตั้งแบบปกติ (ข้อ 2)

1. จดเวลาเริ่ม แล้วเปิด Start กดพิมพ์ในช่องค้นหาด้วย ລາວ / Kaoke Typing (`sabaidi`)
   ให้ SearchHost โหลด `kaoke.dll` และเชื่อมต่อ pipe ไว้ก่อน
2. **server หยุด:** `& 'C:\Program Files\KaokeTyping\KaokeServer.exe' /q`
   (หรือ `stop_service.bat`) ตรวจว่า `Get-Process KaokeServer` ไม่เจอ
3. เปิด Start แล้วพิมพ์ในช่องค้นหาอีกหลายตัว (ทั้ง Kaoke และสลับเป็น ABC ด้วย Shift)
   - [ ] Start search ไม่ปิดหรือกะพริบหายไปเอง ตัวอักษรยังพิมพ์ลงช่องได้ (อาจเป็นตัวอักษรอังกฤษ
     เพราะไม่มี server ให้แปลง) แอปอาจหน่วงได้ไม่เกินราว 5 วินาทีต่อการกดแป้น
4. **server กลับมา:** `& 'C:\Program Files\KaokeTyping\start_service.bat'` หรือรอให้ IME
   เปิดให้เองหลังกดหลายครั้ง แล้วพิมพ์ใน Start search อีกครั้ง
   - [ ] ไม่ล่ม และพิมพ์ `sabaidi` ได้ ສະບາຍດີ อีกครั้ง (อาจต้องกดสองสามแป้นก่อนจะเชื่อมต่อใหม่)
5. ทำข้อ 2-4 ซ้ำอีกครั้งด้วยการรีสตาร์ต server ระหว่างที่ช่องค้นหาเปิดค้างไว้
6. ตรวจ Event Viewer ตั้งแต่เวลาที่จดไว้ (PowerShell ธรรมดา อ่านอย่างเดียว):

   ```powershell
   $since = (Get-Date).AddMinutes(-30)   # หรือเวลาที่จดไว้
   Get-WinEvent -FilterHashtable @{LogName='Application'; StartTime=$since} |
     Where-Object { $_.ProviderName -in 'Application Error','Windows Error Reporting','Application Hang' } |
     Format-List TimeCreated, ProviderName, Message
   ```

   - [ ] ไม่มีรายการของ `SearchHost.exe` (หรือแอปใดที่ Faulting module เป็น `kaoke.dll`/`ntdll.dll`
     พร้อม `0xc0000008` หรือ `0xc000041d`) ถ้ามี ให้แนบข้อความทั้งรายการ และไฟล์
     `%LOCALAPPDATA%\CrashDumps\SearchHost.exe.*.dmp` ถ้ามี
7. ทำซ้ำข้อ 1-6 กับ Sticky Notes และช่องค้นหาใน Settings (แอป AppContainer อื่น)

## 13. ความปลอดภัยของ IPC (Pass B: H1, M1, M2, M3, L1, L2, L5, T7)

Pass B แก้ฝั่ง server ของ pipe: session ของ RIME ผูกกับการเชื่อมต่อ (connection) ที่สร้างมัน
(แอปหนึ่งอ่านหรือส่งแป้นเข้า session ของแอปอื่นไม่ได้), แต่ละการเชื่อมต่อมี buffer ของตัวเอง
(คำตอบของแอปหนึ่งไม่ไปโผล่ในอีกแอป), คำสั่งควบคุม (ปิด server, maintenance, เมนูถาด) ไม่รับจากแอป
Store/low integrity, KaokeServer ที่เริ่มแบบ low integrity ออกทันที และที่เริ่มแบบ elevated ส่งต่อให้
Explorer เริ่มแบบไม่ elevated CI แค่ compile ข้อนี้คือสิ่งเดียวที่พิสูจน์ว่าพฤติกรรมถูก ทำบน build
ใหม่หลังติดตั้งแบบปกติ (ข้อ 2) ถ้ามี DebugView (Sysinternals) ให้เปิดไว้ระหว่างทดสอบ (เปิด Capture
Global Win32 ไม่ต้อง) และจดบรรทัดที่ขึ้นต้นด้วย `KaokeServer:` หรือ `KaokeDeployer:`

**A. สองแอปพิมพ์พร้อมกัน (H1, M1)**

1. เปิด Notepad สองหน้าต่าง (หรือ Notepad กับ WordPad/Chrome) วางข้างกัน เลือก Kaoke Typing ทั้งสอง
2. พิมพ์ `sabai` ในหน้าต่างแรกโดย**ยังไม่กด Space** แล้วคลิกไปหน้าต่างที่สอง พิมพ์ `khopjai` แล้วกด Space
   - [ ] หน้าต่างที่สองได้คำของ `khopjai` เท่านั้น ไม่มีตัวอักษรของ `sabai` ปน
3. กลับไปหน้าต่างแรก กด Space
   - [ ] ได้คำของ `sabai` (หรือ composition เดิมยังอยู่) ไม่มีของ `khopjai` ปน
4. สลับพิมพ์เร็ว ๆ ระหว่างสองหน้าต่างประมาณ 1 นาที (คำละ 2-3 ตัวอักษรแล้วสลับ) ใช้ทั้ง
   Space, Enter, Backspace, ลูกศรเลือกคำ และ Shift สลับ ABC
   - [ ] ข้อความในแต่ละหน้าต่างมาจากแป้นที่กดในหน้าต่างนั้นเท่านั้น ไม่มีคำโผล่ข้ามหน้าต่าง
   - [ ] กล่องตัวเลือกแสดงตรงหน้าต่างที่กำลังพิมพ์เสมอ แป้นไม่หาย แอปไม่ค้าง
5. ปิดหน้าต่างแรกทั้งที่ยังมี composition ค้าง (ไม่กด Space) แล้วพิมพ์ต่อในหน้าต่างที่สอง
   - [ ] หน้าต่างที่สองพิมพ์ได้ตามปกติ กล่องตัวเลือกไม่หายระหว่างพิมพ์
6. เลือกคำด้วยเมาส์ใน Word (m5: ตั้งแต่ Pass B คำสั่งที่ server ตอบโดยไม่มีเนื้อหาจะล้างคำตอบก่อนหน้าทิ้ง
   ข้อนี้ดูว่าทางเมาส์ยังได้รายการตัวเลือกครบ) เปิด Word ข้าง Notepad พิมพ์ `sabai` ใน Word ให้กล่องตัวเลือกขึ้น แล้ว**คลิกเมาส์**ที่คำที่ 2
   หรือ 3 จากนั้นพิมพ์อีกคำ หมุน**ล้อเมาส์**บนกล่องตัวเลือก (หรือคลิกลูกศรเปลี่ยนหน้าถ้ามี) แล้วคลิกเลือกคำในหน้าใหม่
   ทำสลับกับพิมพ์ใน Notepad (ขั้น 4) สัก 10 รอบ
   - [ ] คำที่ใส่ใน Word ตรงกับคำที่คลิกทุกครั้ง (ไม่ใช่คำแรก ไม่ใช่คำจากหน้าต่างอื่น)
   - [ ] กล่องตัวเลือกไม่ว่างเปล่าหรือค้างหลังคลิก/หมุนล้อ และหน้าที่เปลี่ยนไปแสดงคำถูกต้อง
   - [ ] หลังคลิกเลือก พิมพ์ต่อได้ทันที ไม่มีตัวอักษรหายหรือซ้ำ ไม่มี Application Error ของ Word

**B. แอป Store กับ Word พร้อมกัน (H1, M2)**

1. เปิด Sticky Notes (แอป Store, AppContainer) กับ Word วางข้างกัน ทำข้อ A ขั้น 2-4 ระหว่างสองแอปนี้
   - [ ] ไม่มีข้อความข้ามแอป ทั้งสองแอปพิมพ์ ສະບາຍດີ ได้
2. ใน Sticky Notes กด Shift สลับ ABC/ລາວ หลายครั้ง
   - [ ] สลับได้ตามปกติ (ascii mode ของ session ตัวเองยังทำได้)
3. ใน Sticky Notes คลิกตัวบ่งชี้ภาษา (input indicator) ของ Kaoke บนแถบงาน ถ้ามีเมนูของ Kaoke
   ให้เลือก **Deploy** / **Sync** / **Quit** ทีละอย่าง (ถ้าไม่มีเมนูในแอป Store ให้จดว่า "ไม่มีเมนู" แล้วข้าม)
   - [ ] จากแอป Store คำสั่งเหล่านี้**ไม่มีผล**: ไม่มี KaokeDeployer เด้ง และ `KaokeServer.exe` ยังทำงาน
4. ทำขั้น 3 ซ้ำจาก Word (แอปปกติ) เลือก **Deploy**
   - [ ] KaokeDeployer ทำงาน (หรือ server เข้าสู่ maintenance แล้วกลับมา) และพิมพ์ต่อได้หลังจากนั้น

**C. kill server แล้วเริ่มใหม่ (H1, M3, FIELD-2)**

1. เปิด Notepad, Word และ Sticky Notes พิมพ์ในทุกแอปแล้วเปิดค้างไว้
2. ฆ่า server แบบกะทันหัน: `taskkill /F /IM KaokeServer.exe`
3. พิมพ์ในแต่ละแอปหลายแป้น (ไม่มี server: ตัวอักษรอาจออกเป็นภาษาอังกฤษ แอปอาจหน่วงไม่เกินราว 5 วินาที
   ต่อแป้น) ระหว่างนี้ server อาจเริ่มใหม่เองจากแอปปกติ (`start_service.bat`)
   - [ ] ไม่มีแอปล่มหรือค้าง
4. ถ้า server ยังไม่กลับ: `& 'C:\Program Files\KaokeTyping\KaokeServer.exe'` แล้วพิมพ์ `sabaidi`
   ในทั้งสามแอป
   - [ ] ทั้งสามแอปพิมพ์ได้ ສະບາຍດີ อีกครั้ง (อาจต้องกด 2-3 แป้นก่อนเชื่อมต่อใหม่)
   - [ ] มี `KaokeServer.exe` ตัวเดียว Elevated = No
   - [ ] (DebugView หรือ `%TEMP%\rime.kaoke\KaokeServer.log`) ไม่มี `owner changed`, `DACL changed`,
     `Not serving` หรือ `Stopping`
5. ทำซ้ำขั้น 2-4 สามรอบ แล้วตรวจ Event Viewer ตามข้อ 12 ขั้น 6
   - [ ] ไม่มีรายการ Application Error ของแอปที่ใช้ `kaoke.dll`

**D. Notepad low integrity เปิดก่อน server (T7)**

1. เตรียม Notepad low integrity ตามข้อ 8 (`C:\lowtest\notepad.exe` +
   `icacls ... /setintegritylevel Low`)
2. ปิด server: `& 'C:\Program Files\KaokeTyping\KaokeServer.exe' /q` และปิดแอปอื่นทั้งหมดที่ใช้ Kaoke
   - [ ] `Get-Process KaokeServer -ErrorAction SilentlyContinue` ไม่เจอ
3. เปิด `C:\lowtest\notepad.exe` (Low) เลือก Kaoke Typing แล้วพิมพ์ 10-20 แป้น
   - [ ] แอปไม่ค้าง (ตัวอักษรออกเป็นภาษาอังกฤษได้ เพราะยังไม่มี server)
   - [ ] **ไม่มี** `KaokeServer.exe` เกิดขึ้น (Process Explorer: ไม่มีตัวที่ Integrity = Low แม้แต่ชั่วครู่;
     Notepad low integrity ไม่เรียก `start_service.bat` แล้ว และถ้า server ถูกเริ่มแบบ Low ก็ออกทันที)
4. เปิด Notepad ปกติ (Medium) เลือก Kaoke Typing แล้วพิมพ์ `sabaidi` (หรือรอให้ IME เริ่ม server เอง
   หลังกดหลายแป้น)
   - [ ] `KaokeServer.exe` เริ่ม Integrity = Medium, Elevated = No และ Notepad ปกติพิมพ์ได้ ສະບາຍດີ
5. กลับไปพิมพ์ `sabaidi` ใน Notepad low integrity ตัวเดิม
   - [ ] ได้ ສະບາຍດີ (Notepad Low ใช้ server Medium ได้)
6. (ทางเลือก ยืนยันว่า server แบบ Low ออกเอง) ปิด server ด้วย `/q` แล้วรัน
   `& 'C:\Program Files\KaokeTyping\KaokeServer.exe'` จาก cmd ที่เป็น low integrity
   (เช่น `icacls` คัดลอก `cmd.exe` ไป `C:\lowtest\` ตั้ง Low แล้วเปิด)
   - [ ] ไม่มี `KaokeServer.exe` ค้างอยู่หลัง 5 วินาที แล้ว Notepad ปกติยังเริ่ม server Medium ได้ตามขั้น 4

**E. เริ่มแบบ elevated ถูกส่งต่อให้ Explorer (L1)**

1. ทำข้อ 8 ส่วนแรก (เริ่ม KaokeServer จาก PowerShell admin): ต้องได้ตัวเดียว Elevated = No
2. เปิด Notepad แบบ **Run as administrator** ปิด server ด้วย `/q` แล้วพิมพ์ใน Notepad admin หลายแป้น
   จน IME เริ่ม server เอง (`start_service.bat` จากแอป elevated)
   - [ ] ภายในไม่กี่วินาทีมี `KaokeServer.exe` ตัวเดียว Elevated = **No** และ Notepad admin พิมพ์ได้ ສະບາຍດີ
3. ใน PowerShell admin:
   `(Start-Process 'C:\Program Files\KaokeTyping\KaokeDeployer.exe' -ArgumentList '/deploy' -Wait -PassThru).ExitCode`
   - [ ] exit code = **2** (ส่งต่อให้ Explorer แล้ว: deploy ทำต่อเองเบื้องหลัง ตัว elevated ไม่รู้ผล)
   - [ ] Process Explorer / Task Manager: `KaokeDeployer.exe` ที่ทำงานจริงเป็น Elevated = No
     (ตัว elevated ออกทันที) และหลังจากนั้นพิมพ์ได้ตามปกติ
   - [ ] log ของตัวติดตั้ง (หน้าสุดท้าย Show details) มี `KaokeDeployer.exe /deploy handed to the desktop shell`
     ... `asynchronous` ไม่มีบรรทัด `exit code: 0` ของ deployer
4. (ถ้ามีผู้ใช้ทั่วไป U และบัญชี admin X) over-the-shoulder: sign in เป็น U แล้วเปิด PowerShell
   แบบ **Run as administrator** ใส่รหัสของ X ที่ UAC (PowerShell นี้เป็น X แบบ elevated) แล้วรัน
   `(Start-Process 'C:\Program Files\KaokeTyping\KaokeDeployer.exe' -ArgumentList '/deploy' -Wait -PassThru).ExitCode`
   (KaokeDeployer เป็นโปรแกรมแบบหน้าต่าง: `&` ไม่รอให้จบ และ `$LASTEXITCODE` ไม่ใช่ exit code ของมัน)
   - [ ] exit code = **1** และ `C:\Users\X\AppData\Roaming\KaokeTyping` ไม่ถูกสร้างหรือแก้
     (deployer ที่ elevated ไม่แตะโฟลเดอร์ผู้ใช้ และส่งต่อไม่ได้เพราะ shell เป็นของ U)
   - [ ] รัน `& 'C:\Program Files\KaokeTyping\KaokeServer.exe'` ใน PowerShell เดียวกัน: ไม่มี
     `KaokeServer.exe` ของ X เกิดขึ้น (แอป elevated ของ X ใน session ของ U จึงไม่มี Kaoke: ตั้งใจ)
5. คำสั่งควบคุมจากแอป elevated (m2) ให้ server ตัวปกติ (Elevated = No) ทำงานอยู่ตามขั้น 1 และเปิด DebugView
   server อ่าน token ของ client เพื่อดูว่าเป็นแอป Store/low integrity หรือไม่ ถ้าอ่านไม่ได้จะ**ปฏิเสธ**คำสั่งควบคุม
   (ปลอดภัยไว้ก่อน) ขั้นนี้ดูว่า Windows ให้ server ตัวปกติอ่าน token ของแอป elevated ได้หรือไม่
   1. เปิด Notepad แบบ **Run as administrator** เลือก Kaoke Typing คลิกตัวบ่งชี้ภาษาของ Kaoke แล้วเลือก **Deploy**
      - [ ] KaokeDeployer ทำงาน (หรือ server เข้าสู่ maintenance แล้วกลับมา) และ DebugView **ไม่มี**
        `KaokeServer: cannot read a client's token` (ถ้ามี ให้จดเลข error ท้ายบรรทัด)
   2. ใน PowerShell admin:
      `& 'C:\Program Files\KaokeTyping\KaokeServer.exe' /quit; Start-Sleep 3; Get-Process KaokeServer -ErrorAction SilentlyContinue`
      - [ ] ไม่พบ `KaokeServer` (ออกเองจาก `/quit` ไม่ต้องใช้ `taskkill`)
   3. เริ่ม server ใหม่ตามขั้น 1 แล้วติดตั้งทับด้วยตัวติดตั้งเดิมแบบมีหน้าต่าง (ไม่ใช้ `/S`) ที่หน้าสุดท้ายกด
      **Show details** คลิกขวา → **Copy Details To Clipboard**
      - [ ] มีบรรทัด `taskkill /IM KaokeServer.exe exit code: 128` (ไม่มี server เหลือหลัง `/quit`)
        ถ้าเป็น `exit code: 0` แปลว่า `/quit` ไม่ได้ปิด server และตัวติดตั้งต้อง `taskkill /F` แทน
   - ถ้าข้อ 1-3 ไม่ผ่านและ DebugView มี error **5** (ERROR_ACCESS_DENIED): server ตัวปกติอ่าน token ของแอป
     elevated ไม่ได้ คำสั่งควบคุมจากแอป elevated จึงถูกปฏิเสธ (การพิมพ์ไม่เสีย) แนบบรรทัด DebugView ใน PR:
     ข้อนี้ต้องตัดสินใจออกแบบ (ดู m2 ใน `pass-b-followup-report.md`) ไม่ใช่ช่องโหว่

**F. WER และ WinSparkle (L2, L5)**

```powershell
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\KaokeServer.exe'
```

- [ ] มี `DumpType`, `CustomDumpFlags`, `DumpCount` แต่**ไม่มี** `DumpFolder` (ทั้งติดตั้งใหม่และอัปเกรดทับ
  build เก่า)
- [ ] (build dev ที่ยังใช้ key placeholder) คลิกขวาไอคอนถาด → Check for updates: **ไม่มีอะไรเกิดขึ้น**
  ไม่มีหน้าต่าง WinSparkle ไม่มีการดาวน์โหลด (DebugView: `no update signing key in this build`)

## 14. KaokeServer ตัวเดียวหลัง sign in (FIELD-4)

ผลภาคสนามครั้งที่ 4 (build 0.1.0.49): หลังรีบูต ไม่มี KaokeServer ตัวไหนอยู่รอด (log ของ server
96 ไฟล์ภายในไม่กี่นาที) เพราะ KaokeServer ทุกตัวที่เริ่มใหม่สั่งตัวที่ทำงานอยู่ (หรือกำลังเริ่ม) ให้ปิด
และ IME ของทุกแอปเรียก `start_service.bat` ซ้ำ ๆ เมื่อเชื่อมต่อไม่ได้ ตอนนี้การเริ่มแบบไม่มี argument
ออกเองถ้ามี server อยู่แล้ว มีแค่ `/restart` ที่แทนที่ได้ และ IME เรียก `start_service.bat` ได้ไม่เกิน
1 ครั้งต่อ 10 วินาทีต่อแอป และไม่เรียกเลยขณะ server กำลังเริ่ม ข้อนี้ตรวจว่ามี server ตัวเดียวที่อยู่ต่อ
*(also covered by CI job `install-smoke`: เริ่ม `start_service.bat` 5 ตัวพร้อมกันแล้วต้องเหลือ server ตัวเดียว
และ `/restart` ได้ server ตัวใหม่ตัวเดียว)*

1. ติดตั้ง build ใหม่ ถ้าอัปเกรดทับ 0.1.0.49 ให้**รีบูตหลังติดตั้ง** (แอปที่เปิดอยู่ยังใช้ `kaoke.dll`
   ตัวเก่าที่เรียก `start_service.bat` ไม่หยุด) ถ้าติดตั้งใหม่ให้ sign out แล้ว sign in ใหม่
2. ทันทีหลัง sign in (ภายในราว 30 วินาที) เปิดหลายแอปเร็ว ๆ: Notepad, Word, Sticky Notes,
   ช่องค้นหาใน Start และ Edge หรือ Chrome สลับเป็น Kaoke Typing แล้วพิมพ์ `sabaidi` ในแต่ละแอปทันที
   - [ ] ตัวอักษรแรก ๆ อาจออกเป็นตัวอังกฤษ (`sabaidi`) ระหว่างที่ server กำลังเริ่ม ถือว่าปกติ
     แต่ภายในไม่กี่วินาทีทุกแอปต้องได้ ສະບາຍດີ พร้อมกล่องตัวเลือกคำ
3. ดู Task Manager → Details หรือรันใน PowerShell ปกติ:

   ```powershell
   1..6 | % { Get-Process KaokeServer -ErrorAction SilentlyContinue | Select-Object Id, StartTime; Start-Sleep 10 }
   $since = (Get-Process explorer | Sort-Object StartTime | Select-Object -First 1).StartTime   # เวลา sign in โดยประมาณ
   (Get-ChildItem "$env:TEMP\rime.kaoke\rime.weasel.*.log" | Where-Object LastWriteTime -gt $since).Count
   ```

   - [ ] มี `KaokeServer` **ตัวเดียว** และ Id (PID) เดิมตลอด 1 นาที ไม่เกิดตัวใหม่เรื่อย ๆ
   - [ ] ไฟล์ `rime.weasel.*.log` ที่สร้างหลัง sign in มี 1-2 ไฟล์ (ไม่ใช่หลายสิบไฟล์)
4. พิมพ์ต่อในทุกแอปอีก 1-2 นาที สลับหน้าต่างไปมา
   - [ ] ทุกแอปได้ ສະບາຍດີ และตัวเลือกคำ PID ของ KaokeServer ยังเป็นตัวเดิม
5. ดู log ของ server: `Get-Content "$env:TEMP\rime.kaoke\KaokeServer.log" -Tail 40`
   - [ ] มี `starting, version ...` และ `RIME initialized; serving.` ของ PID ที่ทำงานอยู่
   - [ ] ถ้ามี `another KaokeServer of this user is already running ...; this plain start exits.`
     ถือว่าปกติ (Run key หรือ `start_service.bat` ที่เริ่มซ้ำแล้วออกเอง)
   - [ ] ไม่มี `shutdown requested over the IPC pipe by ...` ในช่วงนี้ (นอกจากตอนที่สั่งเองในข้อ 6)
6. **รีสตาร์ตแบบตั้งใจ:** คลิกไอคอน Kaoke ที่แถบภาษา → **Restart** (หรือรัน
   `& 'C:\Program Files\KaokeTyping\KaokeServer.exe' /restart` ใน PowerShell ปกติ)
   - [ ] หลังราว 5 วินาทีมี `KaokeServer` ตัวเดียว **PID ใหม่** และ Notepad ตัวเดิมพิมพ์ ສະບາຍດີ ได้
   - [ ] `KaokeServer.log` มี `/restart: asking the running KaokeServer to quit.`,
     `shutdown requested over the IPC pipe by pid ... (...\KaokeServer.exe); stopping.` และ
     `/restart: the previous server has exited; serving in its place.`
7. ถ้าข้อใดไม่ผ่าน แนบ `%TEMP%\rime.kaoke\KaokeServer.log` (และ `KaokeServer.log.old` ถ้ามี)
   กับรายชื่อไฟล์ `rime.weasel.*.log` (ชื่อ เวลา และขนาด) ใน PR

**log บอกอะไร:** `KaokeServer.log` เขียนทุกเหตุผลที่ server ไม่เริ่มหรือหยุด เช่น ใครสั่งปิด (PID
และไฟล์ exe ของผู้สั่ง), เริ่มซ้ำแล้วออกเอง, `/restart`, T7/L1, pipe ใช้ไม่ได้, รหัสตอนออก
(รายละเอียดใน `docs/identity.md` หัวข้อ "One server per session (FIELD-4)") ส่วน log ของ RIME
(`rime.weasel.*.log`, ตัวเลขท้ายชื่อไฟล์คือ PID) จบที่ `loading config file ...weasel.yaml` เป็นปกติ
แม้ server ยังทำงานอยู่ จึงบอกไม่ได้ว่า server หยุดเพราะอะไร โปรเซสที่ elevated (ก่อนส่งต่อให้ shell),
บัญชี service และโปรเซส sandboxed ไม่เขียนไฟล์นี้ ดูได้ใน DebugView เท่านั้น

## 15. ตารางສະຫຼະ/ພະຍັນຊະນະ และโหมดตัวอักษร

ติดตั้ง build ใหม่ แล้วตรวจหน้าตารางตัวอักษรลาวและโหมดตัวอักษร (พิมพ์ `` ` `` แล้วตามด้วยเสียง)
*(also covered by CI job `install-smoke`: มี `KaokeTable.html` ใน Program Files, มีทางลัดใน Start menu
ของ all users หนึ่งอัน และหายหมดหลังถอนการติดตั้ง)*

1. เปิด Start menu แล้วเลือกรายการ **Kaoke Typing – ຕາຕະລາງສະຫຼະ ແລະ ພະຍັນຊະນະ**
   - [ ] หน้าตารางเปิดในเบราว์เซอร์ และตัวอักษรลาวแสดงถูกต้อง (ไม่เป็นกล่องสี่เหลี่ยม)
2. ใน Notepad สลับเป็น Kaoke Typing แล้วพิมพ์ `` `kh ``
   - [ ] กล่องตัวเลือกมี ຂ ຄ และกด `2` ได้ ຄ
3. พิมพ์ `` ` `` ตัวเดียว
   - [ ] กล่องตัวเลือกแสดงตัวอักษรทั้งหมดแบ่งหน้า กด `-` / `=` เปลี่ยนหน้าได้
4. พิมพ์ `` ` `` แล้วกด Enter
   - [ ] ได้เครื่องหมาย `` ` `` ตัวจริงในเอกสาร
5. พิมพ์ `sabaidi`
   - [ ] ยังได้ ສະບາຍດີ เหมือนเดิม (โหมดตัวอักษรไม่กระทบการพิมพ์ปกติ)
6. พิมพ์ `` `k `` แล้วกด Space จากนั้นพิมพ์ `` `ek `` แล้วกด Space
   - [ ] ได้ ກ່ (ກ ตามด้วยไม้เอก) และกล่องตัวเลือกของ `` `ek `` แสดงเครื่องหมายไม้เอกตัวเดียวให้เห็น
7. พิมพ์ `` ``` `` (backtick สามครั้ง) แล้วกด Enter
   - [ ] ได้ `` ``` `` สามตัว ไม่มี ະ และไม่มีกล่องตัวเลือกค้าง Enter ขึ้นบรรทัดใหม่ตามปกติ
8. ถอนการติดตั้ง
   - [ ] รายการ Kaoke Typing ใน Start menu หายไป และไม่มี `KaokeTable.html` เหลือใน `C:\Program Files\KaokeTyping`

## 16. หน้าต่างตั้งค่า: ปุ่มเลือกคำและคำย่อ

ติดตั้ง build ใหม่ แล้วตรวจหน้าต่าง **Kaoke Typing – ຕັ້ງຄ່າ** ที่เปิดจากเมนู **Settings** ของไอคอน Kaoke Typing
ในแถบงาน (tray) ไฟล์ที่หน้าต่างนี้เขียนอยู่ใน `%AppData%\KaokeTyping`: `lao_karaoke.custom.yaml` และ
`lao_karaoke_custom_phrase.txt` (ก่อนเขียนจะสำรองเป็น `<ชื่อไฟล์>.bak`)
*(also covered by CI job `install-smoke`: ตั้ง Enter แล้วกลับเป็น Space และเพิ่มคำย่อ `khj` ผ่าน `KaokeDeployer.exe /kaoke-*`
ซึ่งใช้โค้ดบันทึกเดียวกับหน้าต่างนี้ แล้วตรวจไฟล์ `.bak` และ schema ที่ deploy แล้ว แต่ CI ไม่ได้เปิดหน้าต่างและไม่ได้พิมพ์จริง)*

1. คลิกขวาไอคอน Kaoke Typing ใน tray แล้วเลือก **Settings**
   - [ ] หน้าต่าง **Kaoke Typing – ຕັ້ງຄ່າ** เปิดขึ้น ตัวอักษรลาวบนป้ายและปุ่มแสดงถูกต้อง (ไม่เป็นกล่องสี่เหลี่ยม
     สระและวรรณยุกต์ไม่ถูกตัด) ไม่มีอีโมจิ 📖 บนปุ่มตาราง
   - [ ] ฟอนต์: ข้อความลาวทุกจุด (ป้าย, กรอบ **ປຸ່ມເລືອກຄຳ / Select key**, ปุ่มเลือก radio, ปุ่มกด, หัวคอลัมน์และแถวในตาราง,
     บรรทัดสถานะ) เป็นฟอนต์ **Phetsarath OT** ส่วนภาษาอังกฤษ ตัวเลข และเครื่องหมาย (เช่น `/ Select key`, `Style…`)
     เป็น **Times New Roman** สองฟอนต์อยู่บนเส้นฐาน (baseline) เดียวกันในบรรทัดเดียว ขนาดตัวอักษรลาวและอังกฤษดูใกล้เคียงกัน
     ปุ่มยังมีหน้าตาแบบ Windows (ปุ่ม **ບັນທຶກ / Save** มีกรอบปุ่มหลัก, เปลี่ยนสีเมื่อชี้เมาส์/กด, ปุ่มที่ใช้ไม่ได้เป็นสีเทา)
     กด Tab แล้วเห็นกรอบโฟกัสบนปุ่ม/ตัวเลือก/แถวในตาราง และหน้าต่าง Add/Edit ก็เป็นแบบเดียวกัน (ช่อง **ຄຳເຕັມ / Full word**
     ใช้ Phetsarath OT ช่อง **ຄຳຫຍໍ້ / Short word** และรายการ drop-down ใช้ Times New Roman) แถบชื่อหน้าต่างและกล่องข้อความ
     (MessageBox) ยังเป็นฟอนต์ของระบบ ซึ่งถูกต้อง (Windows วาดเอง)
   - [ ] เครื่องที่ไม่มีฟอนต์ Phetsarath OT (หรือ VM ที่ยังไม่ได้ติดตั้ง): ข้อความลาวใช้ **Saysettha OT** แทน ถ้าไม่มีอีกก็ใช้
     **Leelawadee UI** ตัวอักษรลาวยังอ่านได้ครบ ไม่เป็นกล่องสี่เหลี่ยม (ตัวติดตั้งไม่ได้ติดตั้งฟอนต์และไม่แก้ registry)
   - [ ] เปิด High contrast (Settings > Accessibility > Contrast themes) แล้วเปิดหน้าต่างอีกครั้ง: ข้อความทุกจุดอ่านได้
     ตามสีของธีม high contrast
   - [ ] เลือก **Settings** อีกครั้งขณะหน้าต่างยังเปิดอยู่: หน้าต่างเดิมขึ้นมาด้านหน้า ไม่มีหน้าต่างที่สอง
     (Task Manager มี `KaokeDeployer.exe` ตัวเดียว)
2. เลือก **Enter** ในกลุ่ม **ປຸ່ມເລືອກຄຳ / Select key** แล้วกด **ບັນທຶກ / Save** (หน้าต่างปิดเองเมื่อบันทึกสำเร็จ)
   จากนั้นใน Notepad สลับเป็น Kaoke Typing
   - [ ] พิมพ์ `sabaidi` แล้วกด Enter ได้ ສະບາຍດີ และกด Enter ของแป้นตัวเลข (numpad) ก็ได้ ສະບາຍດີ เช่นกัน
   - [ ] พิมพ์ `sabaidi` แล้วกด Space ได้ `sabaidi ` (ตัวอักษรละตินตามด้วยช่องว่าง)
   - [ ] พิมพ์ `sabaidi` กดลูกศรลง (↓) หนึ่งครั้งไปที่ ສະບາຍ แล้วกด Enter (กล่องตัวเลือกเหลือ ດີ) จากนั้นกด Space:
     ได้ `ສະບາຍdi ` (คำที่เลือกไว้แล้วไม่หายไป)
   - [ ] กด Shift ระหว่างพิมพ์ยังได้ตัวอักษรดิบ (ABC) เหมือนเดิม
3. เปิด Settings อีกครั้ง
   - [ ] เลือก **ທັງສອງ / Both** แล้ว Save: ทั้ง Space และ Enter เลือกคำแรกได้
   - [ ] เลือก **Space** แล้ว Save: กลับเป็นแบบเดิม (Space เลือกคำ, Enter ได้ตัวอักษรละติน)
4. เปิด Settings กด **ເພີ່ມ / Add** แล้วพิมพ์ ຂ້ອຍຮັກເຈົ້າ ในช่อง **ຄຳເຕັມ / Full word** (ติ๊ก **ເຕີມອັດຕະໂນມັດ / Auto-fill** ไว้)
   - [ ] ช่อง **ຄຳຫຍໍ້ / Short word** ขึ้น `khj` เอง
   - [ ] Kaoke Typing ยังเปิดอยู่ในโหมดลาว (ລາວ) คลิกที่ช่อง **ຄຳຫຍໍ້ / Short word** ลบข้อความเดิม แล้วพิมพ์ `abc`: ได้ตัวอักษรละติน
     `abc` ลงในช่องทันที ไม่มีกล่องตัวเลือกคำขึ้นมา (ช่องนี้ปิด IME ไว้) จากนั้นลบ `abc` แล้วพิมพ์
     ` khj ` (มีช่องว่างหน้าและหลัง): ปุ่ม OK ยังกดได้ (ช่องว่างหน้า/หลังไม่นับ บันทึกเป็น `khj`)
   - [ ] กด OK แล้ว Save จากนั้นใน Notepad พิมพ์ `khj` ได้ ຂ້ອຍຮັກເຈົ້າ ในกล่องตัวเลือก
5. เปิด Settings กด Add แล้วเอาติ๊ก Auto-fill ออกก่อนพิมพ์ ຂ້ອຍຮັກເຈົ້າ
   - [ ] ช่อง Short word ว่างอยู่ `khj` มีแค่ในรายการ drop-down ของช่องนั้น กด Cancel
   - [ ] เลือกแถว ຂ້ອຍຮັກເຈົ້າ กด **ແກ້ໄຂ / Edit** เปลี่ยน Short word เป็น `khjj` กด OK: ตารางเปลี่ยนตาม
   - [ ] เลือกแถวเดิม กด **ລຶບ / Delete** แล้ว Save: ใน Notepad พิมพ์ `khj` และ `khjj` ไม่มี ຂ້ອຍຮັກເຈົ້າ แล้ว
6. กด Add พิมพ์ Full word ຂ້ອຍ
   - [ ] Short word `sabaidi`: มีคำเตือน "ຄຳຫຍໍ້ນີ້ກົງກັບການສະກົດປົກກະຕິ / also a normal spelling — your shortcut will
     appear in its list" แต่ปุ่ม OK ยังกดได้
   - [ ] Short word `KHJ` (ตัวพิมพ์ใหญ่): ปุ่ม OK กดไม่ได้ กด Cancel
7. เปิด Settings (ไม่ต้องเปิดหน้าต่าง Add/Edit; ถ้าเปิดอยู่ให้ปิดก่อน) กดปุ่มเลือก **Enter** (radio) — ข้อนี้ทำให้
   หน้าต่างตั้งค่าเป็นหน้าต่างที่รับแป้นพิมพ์ และทำให้การ Save ครั้งนี้ deploy จริง — แล้วพิมพ์ `sabaidi` ด้วย Kaoke Typing
   จนกล่องตัวเลือกคำขึ้นมาค้างอยู่ (ยังไม่กด Space/Enter) จากนั้นคลิก **ບັນທຶກ / Save** ทันที
   หลังจบข้อนี้ เปิด Settings แล้วตั้งกลับเป็น **Space** และ Save
   - [ ] หน้าต่างไม่ค้าง: ปุ่มทั้งหมดเป็นสีเทาระหว่างบันทึก กล่องตัวเลือกคำหายไป แล้วหน้าต่างปิดเอง (หรือแสดงข้อความ)
   - [ ] KaokeServer ยังทำงานอยู่ (ไอคอนใน tray ยังอยู่, Task Manager ยังมี `KaokeServer.exe`)
   - [ ] ใน Notepad พิมพ์ `sabaidi` ยังได้ ສະບາຍດີ
8. เปิด Settings เลือกปุ่มอื่นในกลุ่ม Select key (หรือเพิ่มคำย่อ) แต่ยังไม่ Save แล้วกด **ຍົກເລີກ / Cancel**
   - [ ] มีกล่องถาม "ຖິ້ມການປ່ຽນແປງບໍ? / Discard changes?" กด No: หน้าต่างตั้งค่ายังเปิดอยู่ ค่าที่เลือกยังอยู่
   - [ ] กด Esc และกดปุ่ม X มุมขวาบน: ถามเหมือนกัน กด Yes: หน้าต่างปิด ไฟล์ใน `%AppData%\KaokeTyping` ไม่เปลี่ยน
   - [ ] เปิด Settings แล้วกด Cancel ทันทีโดยไม่เปลี่ยนอะไร: หน้าต่างปิดเลย ไม่มีกล่องถาม
9. เปิด Settings
   - [ ] กด **ຕາຕະລາງ ພະຍັນຊະນະ ແລະ ຕົວສະກົດ**: หน้าตารางตัวอักษร (`KaokeTable.html` ในโฟลเดอร์ติดตั้ง) เปิดในเบราว์เซอร์
   - [ ] กด **ຮູບແບບ / Style…**: หน้าต่างเลือกธีมเดิมของ Weasel เปิดขึ้น เลือกธีมแล้ว OK และ Save
     (หรือ Cancel หน้าต่างตั้งค่า) แล้วกล่องตัวเลือกใน Notepad ใช้ธีมใหม่
10. ปิด Settings ใส่บรรทัด `patch: {` ใน `%AppData%\KaokeTyping\lao_karaoke.custom.yaml` (จดค่า SHA-256 ไว้ก่อน:
   `Get-FileHash`) แล้วเปิด Settings
   - [ ] ปุ่มเลือก Space/Enter/ທັງສອງ เป็นสีเทา มีบรรทัดบอกเหตุผล และมีปุ่ม **ເປີດໂຟນເດີ / Open folder** ที่เปิดโฟลเดอร์
     `%AppData%\KaokeTyping`
   - [ ] ตารางคำย่อยังใช้ได้ กด Save หรือ Cancel แล้ว SHA-256 ของ `lao_karaoke.custom.yaml` ไม่เปลี่ยน
   - [ ] ลบบรรทัด `patch: {` ออก แล้ว Deploy จาก tray: พิมพ์ `sabaidi` ได้ตามปกติ

## ผลการทดสอบ (กรอกแล้วแปะใน PR)

| ข้อ | Windows 10 x64 (build ...) | Windows 11 x64 (build ...) | หมายเหตุ |
| --- | --- | --- | --- |
| 0 SHA-256 และ Properties | | | |
| 1 SmartScreen | | | |
| 2 ติดตั้งปกติ, Win+Space ทันที, User Profile\lo, กล่อง "Installation completed" | | | |
| 2 KaokeServer ไม่ elevated, `LanguageListInstallId` | | | |
| 2 ไม่มีหน้าต่าง WinSparkle | | | |
| 3 FIELD-1: `sabaidi` → ສະບາຍດີ ตัวแรก, Shift → ABC `hello` ได้ `hello` | | | |
| 3 Notepad / Chrome / Word / Sticky Notes | | | |
| 3 ฟอนต์ Phetsarath OT | | | |
| 4 อยู่ร่วมกับ Weasel, ถอนแล้ว Weasel และ `%AppData%\Rime` อยู่ครบ | | | |
| 5 อัปเกรด: คำที่เรียนรู้อยู่, ไม่มีหน้าต่าง KaokeSetup, ลำดับภาษาไม่เปลี่ยน | | | |
| 6 `/S` exit 0 (ทับของเดิม 0, หรือ 3010 เมื่อ DLL ถูกใช้อยู่) ไม่มีหน้าต่างค้าง | | | |
| 7 ถอนขณะใช้งาน: ไม่มี service/โปรเซส/รายการลาว | | | |
| 7 lo-LA ค้างใน `Get-WinUserLanguageList` หรือไม่ | | | |
| 7 FIELD-3: ไม่มี TIP/CLSID key (ทั้ง 2 view), ไม่มี `kaoke*.dll*` หลัง restart, `/u exit code: 0` | | | |
| 8 Sticky Notes / Store / Start search / Notepad admin; เริ่มจาก PowerShell admin แล้ว server Elevated = No | | | |
| 8 แอป low integrity (ถ้าทำได้) | | | |
| 9 ชื่อ pipe มี SID + session, SDDL ไม่มี `WD` | | | |
| 9 B เชื่อมต่อ/สร้าง instance ไม่ได้ (runas และสลับผู้ใช้) | | | |
| 9 B แย่งชื่อ: KaokeServer ไม่เริ่ม, B อ่านได้ 0 ไบต์, แอปไม่ค้าง | | | |
| 9 A และ B ใช้พร้อมกันได้ | | | |
| 10 รีสตาร์ต `/q` + start: KaokeServer อยู่ต่อ, Notepad/Sticky Notes ตัวเดิมพิมพ์ได้ | | | |
| 10 รีสตาร์ตด้วย KaokeSetup modify, กล่อง "Modified successfully", server ไม่ elevated | | | |
| 11A over-the-shoulder: server/รายการภาษา/deploy เป็นของ U, X ไม่ถูกแตะ | | | |
| 11B SYSTEM `/S`: ไม่มี server ของ SYSTEM, U ใช้ได้หลัง sign in | | | |
| 11C ลบ Kaoke เองแล้วไม่ถูกเพิ่มกลับ | | | |
| 12 FIELD-2: Start search ไม่ล่มเมื่อ server หยุด/กลับมา, Event Viewer ไม่มี SearchHost | | | |
| 13A สองแอปพิมพ์พร้อมกัน: ไม่มีข้อความข้ามหน้าต่าง, ปิดแอปหนึ่งแล้วอีกแอปพิมพ์ต่อได้ | | | |
| 13A6 Word: คลิกเมาส์เลือกคำที่ 2-3 และหมุนล้อเปลี่ยนหน้า ได้คำที่คลิกทุกครั้ง กล่องไม่ว่าง/ไม่ค้าง | | | |
| 13B Sticky Notes + Word พร้อมกัน; Shift ใน Store ได้; Deploy/Quit จาก Store ไม่มีผล, จาก Word ได้ | | | |
| 13C `taskkill /F` server 3 รอบ: ทุกแอปกลับมาพิมพ์ได้, ไม่มี Application Error | | | |
| 13D Notepad Low เปิดก่อน: ไม่มี server Low, server Medium เริ่มจาก Notepad ปกติ แล้ว Low พิมพ์ได้ | | | |
| 13E เริ่มจากแอป elevated: server Elevated = No; `KaokeDeployer /deploy` จาก admin ทำงานแบบไม่ elevated | | | |
| 13E5 Deploy จาก Notepad admin ได้, `/quit` จาก PowerShell admin ปิด server เอง, log ตัวติดตั้ง `taskkill ... exit code: 128` (ถ้าไม่ผ่าน: เลข error ใน DebugView) | | | |
| 13F ไม่มี WER `DumpFolder`; Check for updates ใน dev build ไม่มีผล | | | |
| 14 FIELD-4: หลัง sign in เปิดหลายแอปพิมพ์ทันที: KaokeServer ตัวเดียว PID เดิม 1 นาที, ทุกแอปได้ตัวเลือกคำ, log RIME 1-2 ไฟล์ | | | |
| 14 Restart จากแถบภาษา (`/restart`): ตัวเดียว PID ใหม่ พิมพ์ได้; `KaokeServer.log` มีเหตุผลครบ | | | |
| 15 ตารางตัวอักษร: Start menu เปิดหน้าได้ ฟอนต์ลาวถูก, `` `kh `` ได้ ຂ ຄ และ `2` ได้ ຄ, `` ` `` เดี่ยวแบ่งหน้า -/=, `` ` `` + Enter ได้ `` ` ``, `sabaidi` ไม่เปลี่ยน, ถอนแล้วรายการหาย | | | |
| 16 ตั้งค่า: Settings ซ้ำได้หน้าต่างเดิม, ลาวเป็น Phetsarath OT อังกฤษเป็น Times New Roman บนเส้นฐานเดียวกัน (ไม่มี Phetsarath OT ใช้ฟอนต์สำรอง), Enter/Space/Both ตามที่เลือก (รวม Enter ของ numpad, ↓+Enter แล้ว Space ได้ `ສະບາຍdi `), ช่อง Short word พิมพ์ได้ละตินแม้ Kaoke เปิดโหมดลาว, Cancel/Esc/X ถามเมื่อยังไม่ Save, Add `khj` → ຂ້ອຍຮັກເຈົ້າ, Auto-fill ปิดแล้วอยู่แค่ใน drop-down, Edit/Delete, คำเตือน R4 และ `KHJ` กด OK ไม่ได้, Save ขณะกล่องตัวเลือกค้างไม่ค้าง/server อยู่, ปุ่มตาราง/Style, `patch: {` ปุ่มเลือกเป็นสีเทาและไฟล์ไม่เปลี่ยน | | | |

แนบ log จาก `%TEMP%\rime.kaoke` ถ้าข้อใดไม่ผ่าน
