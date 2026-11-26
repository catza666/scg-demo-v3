# เริ่มต้นใช้งาน (ภาษาไทย)

## สิ่งที่ทำไว้ให้แล้ว
- Machine Simulator จำลอง IMM-001, IMM-002, IMM-003
- FastAPI รับข้อมูลและตรวจสอบชนิด/ช่วงค่าก่อนบันทึก
- PostgreSQL ผ่าน Docker Compose (หรือ SQLite สำหรับทดลองแบบไม่ใช้ Docker)
- Dashboard แสดง RUN / STOP / ALARM / OFFLINE, Job, Product, Cycle Time, Good/Reject
- Historical Data, Alarm History และค้นหา Job Number
- Architecture Diagram, README ภาษาอังกฤษ และโครง Presentation 10 หน้า

## วิธี Run แบบเร็ว (Windows)
1. ติดตั้ง Docker Desktop และเปิดโปรแกรมให้ทำงาน
2. เปิด PowerShell ที่โฟลเดอร์โปรเจกต์
3. สั่ง `docker compose up --build`
4. เปิด `http://localhost:8000` ดู Dashboard
5. เปิด PowerShell อีกหน้าต่าง เข้าโฟลเดอร์โปรเจกต์ แล้วสั่ง:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install requests
python simulator/simulator.py
```

6. ทดสอบ API ได้ที่ `http://localhost:8000/docs`

## สาธิต OFFLINE
หยุด Simulator ด้วย Ctrl+C แล้วรอเกิน 15 วินาที เครื่องจะเปลี่ยนเป็น OFFLINE หรือใช้คำสั่ง:

```powershell
python simulator/simulator.py --offline-machine IMM-003 --offline-after 5
```

## จุดที่ต้องซ้อมอธิบาย
- ทำไม OFFLINE ต้องคำนวณจาก Last Seen ไม่ใช่เชื่อสถานะล่าสุดที่ค้างอยู่
- ทำไมแยก Machine / Production Job / Telemetry / Alarm
- ทำไม Dashboard ต้องเรียก API ไม่ควรต่อ Database โดยตรง
- ถ้าขยาย 3 เป็น 200 เครื่อง จะเพิ่ม Edge Gateway, MQTT Broker, Buffer, Queue และแบ่ง OT/IT Network อย่างไร

**หมายเหตุ:** Prototype นี้ใช้ข้อมูลจำลอง ไม่ได้เชื่อมต่อ PLC หรือเครื่องจักรจริง และยังไม่ใช่ระบบ Production ที่ผ่าน Security/HA/Backup validation.
