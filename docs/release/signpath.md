# เซ็น Authenticode ด้วย SignPath Foundation

ตอนนี้ตัวติดตั้งและไฟล์ข้างใน (`KaokeServer.exe`, `kaoke*.dll` ฯลฯ) ยังไม่ได้เซ็น
Authenticode ผู้ใช้จึงเห็นคำเตือน SmartScreen ("Windows protected your PC" →
More info → Run anyway ดู `docs/testing/manual-install-test.md` ข้อ 1)
SignPath Foundation ให้ใบรับรองเซ็นโค้ดฟรีแก่โปรเจกต์ open-source

ลายเซ็นนี้แยกจากลายเซ็น EdDSA ของอัปเดต (`docs/release/update-signing.md`):
Authenticode ทำให้ Windows เชื่อถือไฟล์ ส่วน EdDSA ทำให้ WinSparkle เชื่อถือ appcast
ต้องเซ็น Authenticode **ก่อน** เซ็น EdDSA เพราะ Authenticode เปลี่ยนไบต์ของไฟล์

## สิ่งที่เจ้าของโปรเจกต์ต้องทำเอง

1. อ่านเงื่อนไขที่ https://signpath.org/ (โปรเจกต์ต้องเป็น open-source ด้วยสัญญาอนุญาตที่
   OSI รับรอง: Kaoke Typing ใช้ GPL-3.0, repo ต้องเป็น public, build บน CI ที่ตรวจสอบได้,
   ไม่มีมัลแวร์หรือการเก็บข้อมูลผู้ใช้; Kaoke Typing ไม่ส่งข้อความที่พิมพ์ออกจากเครื่อง)
2. สมัครด้วย repo `https://github.com/panngeun6531/kaoke-typing` ระบุ:
   - ชื่อผลิตภัณฑ์ `Kaoke Typing` และ publisher ที่ต้องการให้ปรากฏในลายเซ็น
   - ไฟล์ที่จะเซ็น: `kaoke-typing-<version>-installer.exe` และไฟล์ใน installer
     (`KaokeServer.exe`, `KaokeDeployer.exe`, `KaokeSetup.exe`, `kaoke.dll`,
     `kaokex64.dll`, `kaokeARM.dll`, `kaokeARM64.dll`, `kaokeARM64X.dll`)
   - workflow ที่ build: `.github/workflows/build-installer.yml`
3. เมื่อได้รับอนุมัติ ติดตั้ง SignPath GitHub App ให้ repo แล้วจดค่า organization ID,
   project slug, signing policy slug (เช่น `release-signing`) และ artifact configuration
4. สร้าง API token ของ SignPath แล้วใส่เป็น secret `SIGNPATH_API_TOKEN` ของ environment
   `release` (environment เดียวกับกุญแจ EdDSA ซึ่งมี required reviewer)
5. ตั้ง signing policy ให้รับเฉพาะ build จากแท็ก `v*` ของ repo นี้

## จุดที่จะเพิ่มใน `build-installer.yml` เมื่อได้รับอนุมัติ

ใช้ action ทางการ `signpath/github-action-submit-signing-request` โดย **pin ด้วย commit SHA**
เหมือน action อื่นในไฟล์ และส่งเฉพาะ artifact ที่ job `build` สร้าง (job `build` ยังคงมีสิทธิ์
`contents: read` และไม่มี secret)

1. **ไฟล์ข้างในตัวติดตั้ง** (ทำให้ TSF DLL และ KaokeServer มีลายเซ็นด้วย):
   - ใน job `build` หลังขั้น `Check the built binaries` ให้ upload binary เป็น artifact
     (เช่น `kaoke-binaries`) แล้วแยกขั้น `Build the installer` ออกไปเป็น job ใหม่
   - job ใหม่ `sign-binaries` (`needs: build`, `environment: release`, เฉพาะแท็ก `v*`)
     ส่ง `kaoke-binaries` ไปเซ็นกับ SignPath แล้ว upload ไฟล์ที่เซ็นแล้ว
   - job `package` (`contents: read`) ดาวน์โหลดไฟล์ที่เซ็นแล้วกลับไปที่ `weasel/output`
     รัน `makensis` และ `tools/check_installer.py` เหมือนเดิม
2. **ตัวติดตั้ง**: ใน job `release` หลังขั้น `Verify the artifact` และ **ก่อน**
   `Sign the installer (EdDSA)` ส่ง `kaoke-typing-<version>-installer.exe` ไปเซ็น รอผล
   แล้วเขียน `SHA256SUMS` ใหม่จากไฟล์ที่เซ็นแล้ว ขั้นตอนต่อจากนั้น (EdDSA, appcast, publish)
   ใช้ไฟล์ที่เซ็นแล้ว
3. ตรวจผล: เพิ่มขั้น `Get-AuthenticodeSignature <file>` ต้องได้ `Status = Valid`
   ก่อน publish

ระหว่างที่ยังไม่ได้รับอนุมัติ ไม่ต้องเปลี่ยนอะไร: release ยังปล่อยได้โดยไม่มี Authenticode
(มีเฉพาะ EdDSA) และผู้ใช้จะเห็นคำเตือน SmartScreen ตามข้างบน
