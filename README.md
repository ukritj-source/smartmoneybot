# Smart Money Behavior Trigger Bot v1.0

Python template สำหรับ deploy บน Railway เพื่อรันบอทตรวจจับพฤติกรรม Smart Money เบื้องต้น และส่ง alert ไป Telegram

## สิ่งที่มีใน version 1.0
- รองรับ Railway deploy ทันที
- มี Flask health endpoint (`/` และ `/health`)
- มี background runner polling Binance Futures public API
- มี signal engine เบื้องต้น 3 แบบ
  - LONG TRAP DETECTED → SHORT_BIAS
  - SHORT TRAP DETECTED → LONG_BIAS
  - MOMENTUM IGNITION → continuation bias
- มี alert cooldown กันยิงข้อความซ้ำ
- แยกโครงสร้างไฟล์พร้อมต่อยอดได้

## โครงสร้างโปรเจกต์
```text
smb_trigger_bot_v1_0/
├─ Procfile
├─ nixpacks.toml
├─ requirements.txt
├─ runtime.txt
├─ .env.example
├─ README.md
└─ src/
   ├─ main.py
   ├─ config.py
   ├─ clients/
   │  ├─ binance_client.py
   │  └─ telegram_client.py
   ├─ core/
   │  ├─ engine.py
   │  ├─ models.py
   │  └─ trigger_logic.py
   ├─ services/
   │  └─ runner.py
   └─ utils/
      └─ logging_utils.py
```

## วิธีใช้ local
1. สร้าง virtualenv
2. ติดตั้ง package
   ```bash
   pip install -r requirements.txt
   ```
3. copy env
   ```bash
   cp .env.example .env
   ```
4. ใส่ค่า Telegram token และ chat id
5. รัน
   ```bash
   python -m src.main
   ```

## วิธี deploy บน Railway
1. อัปโหลด zip นี้ไปที่ GitHub หรือแตกไฟล์แล้ว push ขึ้น repo
2. สร้างโปรเจกต์ใหม่ใน Railway
3. Deploy จาก repo
4. ตั้งค่า Environment Variables ตาม `.env.example`
5. Railway จะรันคำสั่งจาก `Procfile` / `nixpacks.toml`

## Environment Variables สำคัญ
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `SYMBOL` เช่น `BTCUSDT`
- `INTERVAL` เช่น `15m`
- `POLL_SECONDS` เช่น `60`
- `MIN_ALERT_SCORE` เช่น `70`
- `ALERT_COOLDOWN_MINUTES` เช่น `30`

## หมายเหตุสำคัญ
- เวอร์ชันนี้เป็น skeleton ที่พร้อมรันและพร้อมต่อยอด ไม่ใช่ระบบ execution bot
- logic เป็น heuristic เบื้องต้น ยังไม่ใช่ institutional-grade confirmation model
- ใช้ public endpoints ของ Binance Futures เป็นหลัก
- ถ้าต้องการ version ต่อไป ควรเพิ่ม
  - multi-timeframe confirmation
  - orderbook / taker aggression เพิ่มเติม
  - persistent storage (Redis / Postgres)
  - Telegram command control
  - web dashboard ที่อ่านง่ายขึ้น
