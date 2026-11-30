# คู่มือสถาปัตยกรรมและการใช้งาน Generic Multi-Slot HIL Test Station
**Hardware-in-the-Loop Firmware Test Station (Multi-DUT & Multi-Slot Bay)**

---

## 1. บทนำและสถาปัตยกรรมระบบ (System Architecture)

ระบบ HIL Test Station นี้ได้รับการปรับปรุงให้เป็น **Generic & Modular Architecture** โดย:
1. **Plant Simulator (Mock Core)**: ใช้บอร์ด **STM32H563ZI (Zephyr RTOS)** ประจำอยู่ในแต่ละ Slot ทำหน้าที่จำลองระบบฟิสิกส์ (แรงดัน, เสียงลมรั่ว, จำลองเซนเซอร์ I2C Target, ตรวจวัด PWM, สัญญาณ Safety E-Stop)
2. **Device Under Test (DUT)**: สามารถเปลี่ยนเป็นบอร์ดประเภทใดก็ได้ (เช่น FPGA Kria KR260, STM32 MCU, ESP32, NXP, RP2040)
3. **Linux HIL Server**: รองรับการเชื่อมต่อหลาย Slot พร้อมกัน โดยมีระบบ Symlink ถาวรผ่าน `udev` ป้องกันพอร์ตสลับกัน

```
+-----------------------------------------------------------------------------------+
|                            Linux HIL Server (Host PC)                             |
|                                                                                   |
|  [Pytest Runner] <---> [DUT Abstraction Layer] <---> [udev Rules: /dev/hil/*]    |
+---------+----------------------------+-----------------------------+--------------+
          | (USB / ST-Link)            | (USB / Serial / SSH)        | (USB Relay)
          v                            v                             v
+--------------------+       +-------------------+         +------------------+
| Plant Mock (STM32) |       |  DUT (FPGA / MCU) |         | USB Power Relay  |
| Nucleo-H563ZI      |       | KR260 / STM32 /.. |         | (Hard Reset Cut) |
+---------+----------+       +---------+---------+         +--------+---------+
          | Standard Pinout            |                            | VCC Line
          +-------->[ Level Shifter ]<-+                            |
                    [ & Protection  ] <-----------------------------+
```

---

## 2. มาตรฐานการต่อสัญญาณทางกายภาพ (Hardware Interfacing Standard)

เพื่อความปลอดภัยและป้องกันความเสียหายของบอร์ด:
> [!IMPORTANT]
> **Level Shifting**: บอร์ด FPGA (เช่น KR260) ใช้แรงดันลอจิก 1.8V หรือ 3.3V ขณะที่บอร์ด MCU บางตัวอาจใช้ 3.3V หรือ 5V 
> **ห้ามต่อตรงระหว่าง STM32 กับ DUT โดยไม่มีวงจรแปลงระดับแรงดัน (Level Shifter / Protection Card)!**

### พินมาตรฐานกลาง (Gold Standard Interposer Pinout)

| สัญญาณ (Signal) | ขาบน Nucleo-H563ZI (Plant) | ทิศทาง (STM32 Ref) | รายละเอียดทางไฟฟ้า |
|---|---|---|---|
| **I2C SCL** | D15 (PB8) | Bidirectional | I2C Target Clock (ต่อ Level Shifter ชนิด Open-Drain e.g. PCA9306) |
| **I2C SDA** | D14 (PB9) | Bidirectional | I2C Target Data (Address 0x58) |
| **PWM In** | D2 (PF15) | Input <- DUT | รับสัญญาณสั่งงาน Airpump จาก DUT (Dual-Edge Capture) |
| **Start/Stop IO** | D3 (PE13) | Output -> DUT | สัญญาณสั่ง Start/Stop จากแพทย์จำลอง |
| **Doctor E-Stop** | D5 (PE11) | Output -> DUT | ปุ่ม Emergency Stop ของแพทย์จำลอง |
| **DUT Solenoid** | D4 (PE14) | Input <- DUT | สัญญาณขับ Solenoid Valve จาก DUT |
| **DUT Trip Status**| D6 (PE9) | Input <- DUT | สัญญาณตัดการทำงานฉุกเฉิน (Safety Tripped) จาก DUT |
| **I2S Audio SD** | D17 (PB15) | Output -> DUT | สัญญาณเสียงลมรั่วจำลอง I2S Digital Mic |
| **I2S Audio WS** | D19 (PB12) | Output -> DUT | I2S Word Select / LRCLK |
| **I2S Audio CLK** | D18 (PB13) | Output -> DUT | I2S Bit Clock (BCLK) |

---

## 3. ขั้นตอนการตั้งค่า Linux Server (Step-by-Step Setup)

### ขั้นตอนที่ 3.1: หาหมายเลข Serial Number ของ ST-Link และอุปกรณ์ในแต่ละ Slot
เสียบสาย USB ของ STM32 และ DUT เข้าที่ Linux Server แล้วรันคำสั่ง:
```bash
# ค้นหา Serial Number ของ ST-Link บน Nucleo-H563ZI
udevadm info -a -n /dev/ttyACM0 | grep '{serial}' | head -n 1
```

### ขั้นตอนที่ 3.2: ติดตั้ง `udev` Rules
คัดลอกไฟล์ [deploy/udev/99-hil-station.rules](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/deploy/udev/99-hil-station.rules) ไปยังเครื่อง Linux Server:
```bash
sudo cp deploy/udev/99-hil-station.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```
เมื่อเสียบสาย อุปกรณ์จะปรากฏเป็น Symlink คงที่:
* `/dev/hil/slot1_mock` (STM32 Plant Mock Slot 1)
* `/dev/hil/slot2_mock` (STM32 Plant Mock Slot 2)
* `/dev/hil/slot1_dut_serial` หรือ `/dev/hil/slot2_dut_serial`

---

## 4. โครงสร้างซอฟต์แวร์และการขยายระบบ (Software Architecture)

### 4.1 ชั้น DUT Abstraction Layer (DAL)
ไฟล์ใน `test_script/dut/`:
* [base_dut.py](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/test_script/dut/base_dut.py): คลาสแม่นิยาม Interface: `connect()`, `flash()`, `reset()`, `send_cmd()`, `read_telemetry()`
* [kr260_dut.py](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/test_script/dut/kr260_dut.py): ควบคุม FPGA ผ่าน SSH และคำสั่ง `xmutil loadapp`
* [mcu_dut.py](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/test_script/dut/mcu_dut.py): ควบคุม MCU ทั่วไปผ่าน PySerial และ Flasher (PyOCD, OpenOCD, esptool, st-flash)
* [factory.py](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/test_script/dut/factory.py): สร้าง Object ตามพารามิเตอร์แบบ Factory Pattern

### 4.2 วิธีการเพิ่ม DUT ชนิดใหม่
หากต้องการเพิ่มบอร์ด DUT ประเภทใหม่ (เช่น บอร์ด MCU พิเศษ หรือ Custom FPGA):
1. สร้าง Subclass สืบทอดจาก `BaseDUT`:
```python
from test_script.dut.base_dut import BaseDUT

class CustomDUT(BaseDUT):
    def connect(self) -> bool:
        ...
    def flash(self, binary_path: str) -> bool:
        ...
    def reset(self, hard: bool = False) -> bool:
        ...
    def send_cmd(self, cmd: str) -> str:
        ...
    def read_telemetry(self) -> dict:
        ...
    def is_healthy(self) -> bool:
        ...
```
2. ลงทะเบียนใน `DUTFactory`:
```python
DUTFactory.register("my_custom_board", CustomDUT)
```
3. กำหนดค่าใน [deploy/config/slots.json](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/deploy/config/slots.json) ใต้ Slot ที่ต้องการ

---

## 5. วิธีการสั่งรันการทดสอบ (Execution Guide)

### 5.1 รันบนเครื่อง Host หรือ Linux HIL PC
```bash
# รันการทดสอบบน Slot 1 (ค่าเริ่มต้น: KR260 FPGA Bay)
pytest test_script/tests/ -v -s --slot=1 --dut-type=kr260 --csv=reports/slot1_results.csv

# รันการทดสอบบน Slot 2 (STM32 MCU Bay)
pytest test_script/tests/ -v -s --slot=2 --dut-type=mcu --csv=reports/slot2_results.csv

# ดรายรันบนเครื่องคอมพิวเตอร์ที่ไม่มีฮาร์ดแวร์จริง (Mock Mode)
python -m pytest test_script/tests/ --collect-only --slot=1 --dut-type=mock
```

### 5.2 รันแบบขนานผ่าน Azure Pipelines (Matrix Execution)
ระบบรองรับ Pipeline [pipelines/generic-multislot-hil.yml](file:///c:/Users/th62034660/Desktop/test/Firmware%20Test%20Station/pipelines/generic-multislot-hil.yml) ซึ่งจะแยก Job รันขนานบนแต่ละ Slot และสร้างรายงานผลแยกไฟล์ให้อัตโนมัติ
