# เตรียมกุญแจเซ็นอัปเดต (WinSparkle EdDSA)

KaokeServer.exe ใช้ WinSparkle 0.9.4 ตรวจอัปเดต (ปิดการตรวจอัตโนมัติไว้เป็นค่าเริ่มต้น)
WinSparkle จะติดตั้งอัปเดตก็ต่อเมื่อลายเซ็น EdDSA ใน `appcast.xml` ตรวจผ่านด้วย public key
ที่ฝังไว้ในโปรแกรม (`EdDSAPub` ใน `weasel/WeaselServer/WeaselServer.rc`)

ขั้นตอนนี้ **เจ้าของโปรเจกต์ทำเองบนเครื่องของตัวเอง** ห้ามให้ผู้อื่น (รวมถึง Claude หรือ
subagent ใด ๆ) สร้าง เห็น หรือถือ private key ส่งต่อได้เฉพาะ public key

## เงื่อนไขก่อนออก release ใด ๆ

**ห้ามสร้างแท็ก `v*` หรือ GitHub Release ใด ๆ** จนกว่า:

1. Task 8 (ปิดช่องโหว่ named pipe, ดู "IPC security" ใน `docs/identity.md`) เสร็จ
   และ CI เขียวบน commit ที่จะออก
2. ทำ `docs/testing/manual-install-test.md` ครบทุกข้อ **รวมข้อ 8 (แอป UWP/Store
   ยังพิมพ์ได้) และข้อ 9 (บัญชีที่สองบนเครื่องเดียวกันเชื่อมต่อ pipe ไม่ได้)** และผ่าน
   บน Windows 10 และ Windows 11
3. **มีไฟล์ sign-off ของเวอร์ชันนั้น commit อยู่ใน commit ที่จะติดแท็ก (O1):**
   `docs/release/signoff/v<a.b.c>.md` คัดลอกจาก `docs/release/signoff/TEMPLATE.md` แล้วกรอก
   ว่าทำข้อไหนของ manual-install-test.md (ทุกข้อต้องเป็น `pass` หรือ `n/a` พร้อมเหตุผล)
   บน Windows build ไหน (ต้องมีทั้ง Windows 10 และ Windows 11) ใครทดสอบ วันที่ และผู้อนุมัติ
   ตรวจเองก่อน push แท็กได้ด้วย `python tools/check_signoff.py --version <a.b.c>`
   job `build` (บนแท็ก) และ job `release` รันคำสั่งเดียวกัน ถ้าไม่ผ่านจะไม่ build/ไม่ publish
4. job `install-smoke` (ติดตั้ง/อัปเกรด/ถอนแบบเงียบบน runner x64 และ ARM64 ทั้งเป็น admin และ
   SYSTEM) เขียว: job `release` ต้องรอ job นี้ (`needs: [build, install-smoke]`)
5. repo `panngeun6531/kaoke-typing` และ `panngeun6531/kaoke-weasel` เป็น public (GPL-3:
   release notes ลิงก์ไปที่ source ของทั้งสอง repo ที่ commit ที่ build)

ก่อนหน้านั้น ข้อความที่ผู้ใช้พิมพ์อาจไปถึงบัญชีอื่นบนเครื่องเดียวกันได้ (pipe ของ Weasel
ต้นฉบับเปิดให้ Everyone) จึงห้ามแจกตัวติดตั้งให้ผู้ใช้ทุกช่องทาง ไม่ใช่แค่ GitHub Release

## สถานะตอนนี้

- `WeaselServer.rc` ยังมี `EdDSAPub EDDSA {"KAOKE_EDDSA_PUBLIC_KEY_PLACEHOLDER"}`
- job `release` ใน `.github/workflows/build-installer.yml` (ทำงานเฉพาะเมื่อ push แท็ก `v*`):
  - **fail** ถ้าไม่มี `docs/release/signoff/v<a.b.c>.md` ที่กรอกครบ (`tools/check_signoff.py`)
  - **fail ทันที** ถ้า environment `release` ไม่มี secret `WINSPARKLE_EDDSA_PRIVATE_KEY`
  - fail ที่ `python tools/check_winsparkle.py weasel --release` ตราบใดที่ยังเป็น placeholder
  - เซ็นแล้วตรวจลายเซ็นกับ public key ใน `WeaselServer.rc` ก่อน publish ถ้าไม่ตรงกันจะ fail
  - จึงไม่มีทางปล่อย release ที่ไม่มีลายเซ็น หรือเซ็นด้วยกุญแจที่โปรแกรมไม่รู้จัก

## 1. สร้างคู่กุญแจ (ครั้งเดียว)

1. ดาวน์โหลด `WinSparkle-0.9.4.zip` จาก
   https://github.com/vslavik/winsparkle/releases/download/v0.9.4/WinSparkle-0.9.4.zip
2. ตรวจ SHA-256 ใน PowerShell ต้องได้
   `6037df37fc263bd1650a1c4949681a9d40ffe991d01f35892a406cb5d103c976`

   ```powershell
   (Get-FileHash .\WinSparkle-0.9.4.zip -Algorithm SHA256).Hash.ToLower()
   ```

3. แตก zip ใช้ `WinSparkle-0.9.4\bin\winsparkle-tool.exe`
   (SHA-256 `0c5412c481be6146313a2af46cce4a928913c94754763a75bb11ef15c9097cc3`)
4. สร้างกุญแจในโฟลเดอร์ที่ไม่อยู่ใน repo และไม่ sync ขึ้น cloud:

   ```powershell
   .\winsparkle-tool.exe generate-key --file kaoke-eddsa-private.key
   ```

   โปรแกรมจะพิมพ์ `Public key: <base64 44 ตัวอักษร>` ออกมา จดค่านี้ไว้
   (ดูซ้ำได้ด้วย `.\winsparkle-tool.exe public-key --private-key-file kaoke-eddsa-private.key`)
5. สำรอง `kaoke-eddsa-private.key` ไว้ในที่ปลอดภัย (เช่น password manager หรือ USB
   ที่เข้ารหัส) ถ้าทำหาย จะออกอัปเดตที่ผู้ใช้รุ่นเดิมยอมรับไม่ได้อีก ถ้ารั่ว ใครก็ปล่อยอัปเดตปลอมได้

## 2. สร้าง environment `release` บน GitHub

1. เปิด https://github.com/panngeun6531/kaoke-typing/settings/environments → **New environment**
   ตั้งชื่อ `release`
   (ทำข้อนี้ **ก่อน** push แท็ก `v*` ครั้งแรก: ถ้า push แท็กก่อน GitHub จะสร้าง environment
   `release` ให้เองแบบ **ไม่มี** required reviewer และไม่จำกัดแท็ก job `release` ยัง fail
   เพราะไม่มี secret แต่ต้องกลับมาตั้งค่าข้อ 2–3 ให้ environment นั้นก่อนใช้จริง)
2. เปิด **Required reviewers** แล้วใส่ชื่อตัวเอง (job `release` จะรอให้กดอนุมัติก่อนทำงานทุกครั้ง)
3. ใน **Deployment branches and tags** เลือก **Selected branches and tags** แล้วเพิ่มกฎ
   แท็ก `v*` เพื่อให้เฉพาะแท็กเวอร์ชันใช้ environment นี้ได้

## 3. ใส่ private key เป็น secret

ใส่ทั้งเนื้อไฟล์เป็น secret ของ environment `release` (ไม่ใช่ secret ของ repo)
โดยส่งผ่าน stdin ไม่ใช้ `--body` เพื่อไม่ให้ private key ไปอยู่ใน command line ของโปรเซส
(ซึ่งโปรแกรมอื่นและ log ของระบบอ่านได้):

```powershell
Get-Content -Raw .\kaoke-eddsa-private.key |
  gh secret set WINSPARKLE_EDDSA_PRIVATE_KEY --env release --repo panngeun6531/kaoke-typing
```

หรือทางหน้าเว็บ: environment `release` → **Add environment secret** → ชื่อ
`WINSPARKLE_EDDSA_PRIVATE_KEY` → วางเนื้อไฟล์ทั้งหมด

ห้าม commit ไฟล์กุญแจ ห้ามวางในแชต issue PR หรือ log

## 4. ส่ง public key ให้ controller

ส่งเฉพาะค่า `Public key:` (base64 44 ตัวอักษร ลงท้ายด้วย `=`) controller จะ:

1. แทน `KAOKE_EDDSA_PUBLIC_KEY_PLACEHOLDER` ใน `weasel/WeaselServer/WeaselServer.rc`
   (fork `kaoke`) ด้วยค่านี้ แล้ว bump submodule
2. รัน `python tools/check_winsparkle.py weasel --release` ต้องผ่าน

## 5. ออก release

1. ตรวจว่า CI บน `main` เขียว (รวม job `install-smoke`) ทำ `docs/testing/manual-install-test.md`
   ครบ และผ่าน "เงื่อนไขก่อนออก release ใด ๆ" ด้านบน
2. กรอก `docs/release/signoff/v<a.b.c>.md` (จาก `TEMPLATE.md`) แล้วรัน
   `python tools/check_signoff.py --version <a.b.c>` ต้องผ่าน แล้ว commit และ merge เข้า `main`
3. `git tag v<a.b.c>` แล้ว `git push origin v<a.b.c>` (แท็กต้องเป็นรูป `v1.2.3` เท่านั้น
   รูปอื่น job `build` จะ fail)
   - **แท็กแรกต้องเป็น `v0.1.1` หรือสูงกว่า** build ที่ไม่ใช่แท็กมี file version
     `0.1.0.<run number>` ส่วนแท็ก `v<a.b.c>` ได้ `a.b.c.0` (ใช้เป็น `sparkle:version`)
     ถ้าใช้ `v0.1.0` จะได้ `0.1.0.0` ซึ่งต่ำกว่า dev build ทุกตัว WinSparkle บนเครื่องที่ลง
     dev build ไว้จะไม่เห็นว่าเป็นรุ่นใหม่ กฎทั่วไป: แท็กใหม่ต้องมากกว่า `0.1.0.<run>` ทุกตัวที่
     แจกออกไปแล้ว และมากกว่าแท็กก่อนหน้า
4. job `build` ตรวจ sign-off แล้วสร้างตัวติดตั้งรุ่น `a.b.c` job `install-smoke` ติดตั้งทดสอบ
   จากนั้น job `release` รออนุมัติ: เปิดไฟล์ sign-off ของแท็กนั้นดูก่อน แล้วกด **Approve**
5. job `release` ตรวจ sign-off อีกครั้ง ตรวจ SHA-256 ของ artifact เซ็น ตรวจลายเซ็น สร้าง
   `appcast.xml` และ release notes (`tools/make_release_notes.py`: commit ของ repo นี้และของ
   fork `kaoke-weasel` พร้อมลิงก์ source และ LICENSE ตาม GPL-3) แล้ว publish GitHub Release
   ที่มีตัวติดตั้ง `appcast.xml` และ `SHA256SUMS`
6. KaokeServer รุ่นที่ติดตั้งอยู่อ่าน feed จาก
   `https://github.com/panngeun6531/kaoke-typing/releases/latest/download/appcast.xml`

## ถ้ากุญแจรั่วหรือหาย

สร้างคู่ใหม่ตามข้อ 1–4 แล้วออกรุ่นใหม่ ผู้ใช้รุ่นเดิมจะไม่ได้รับอัปเดตอัตโนมัติจากกุญแจใหม่
(ลายเซ็นไม่ตรงกับ public key เดิม) ต้องดาวน์โหลดตัวติดตั้งรุ่นใหม่เอง แจ้งผู้ใช้ทาง README
และหน้า Release ถ้ากุญแจรั่ว ให้ลบ secret เดิมทันที
