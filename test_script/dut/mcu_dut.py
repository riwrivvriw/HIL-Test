"""
test_script/dut/mcu_dut.py
DUT Driver สำหรับ Microcontroller ทั่วไป (เช่น STM32, ESP32, NXP, RP2040)
รองรับการสื่อสารผ่าน UART Serial, การ Reset, และการ Flash ผ่าน PyOCD / OpenOCD / esptool
"""

import subprocess
import time
import json
import logging
from typing import Dict, Any, Optional
import serial
from .base_dut import BaseDUT
from .relay_controller import RelayController

logger = logging.getLogger("hil.dut.mcu")


class MCUDUT(BaseDUT):
    """
    Driver สำหรับ MCU DUT รองรับ:
    - เชื่อมต่อผ่าน Serial (COMx บน Windows หรือ /dev/hil/slotX_dut_serial บน Linux)
    - Flash ผ่าน Toolchain มาตรฐาน (pyocd, openocd, esptool, st-flash)
    - Reset ผ่าน DTR/RTS, SWD Debugger, หรือ Power Relay
    """

    def __init__(self, slot_id: int, config: Dict[str, Any]):
        super().__init__(slot_id, config)
        self.port = config.get("serial_port", f"/dev/hil/slot{slot_id}_dut_serial")
        self.baudrate = config.get("baudrate", 115200)
        self.subtype = config.get("subtype", "stm32")
        self.flasher = config.get("flasher", "pyocd")
        self.target_chip = config.get("target_chip", "stm32g4")
        relay_channel = config.get("power_relay_channel", slot_id)
        self.relay = RelayController(channel=relay_channel)
        self.ser: Optional[serial.Serial] = None

    def connect(self) -> bool:
        """เปิดการเชื่อมต่อ Serial พอร์ตกับ MCU"""
        if self.ser and self.ser.is_open:
            return True
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1.0)
            logger.info(f"[Slot {self.slot_id}] MCU connected on {self.port} @ {self.baudrate}")
            return True
        except Exception as e:
            logger.warning(f"[Slot {self.slot_id}] Unable to open MCU serial {self.port}: {e}")
            self.ser = None
            return False

    def disconnect(self) -> None:
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.ser = None

    def is_connected(self) -> bool:
        return self.ser is not None and self.ser.is_open

    def flash(self, binary_path: str, timeout: float = 60.0) -> bool:
        """Flash เฟิร์มแวร์ลงบอร์ด MCU"""
        logger.info(f"[Slot {self.slot_id}] Flashing MCU using {self.flasher} with {binary_path}...")
        self.disconnect()  # ปล่อย Serial ก่อน Flash

        try:
            if self.flasher == "pyocd":
                cmd = ["pyocd", "flash", "-t", self.target_chip, binary_path]
            elif self.flasher in ("stm32programmer", "cube_programmer"):
                # ใช้ STM32CubeProgrammer CLI (Official จาก ST เสถียรสุดสำหรับบอร์ด STM32)
                cmd = ["STM32_Programmer_CLI", "-c", "port=SWD", "-w", binary_path, "0x08000000", "-v", "-rst"]
            elif self.flasher == "esptool":
                cmd = ["esptool.py", "--port", self.port, "write_flash", "0x10000", binary_path]
            elif self.flasher == "st-flash":
                cmd = ["st-flash", "--reset", "write", binary_path, "0x08000000"]
            elif self.flasher == "jlink":
                # ใช้ Segger J-Link CLI
                cmd = ["JLinkExe", "-device", self.target_chip, "-if", "SWD", "-speed", "4000", "-autoconnect", "1", "-CommandFile", binary_path]
            else:
                cmd = ["openocd", "-f", f"target/{self.subtype}.cfg", "-c", f"program {binary_path} verify reset exit"]

            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            success = (res.returncode == 0)
            if success:
                logger.info(f"[Slot {self.slot_id}] MCU flash successful")
            else:
                logger.error(f"[Slot {self.slot_id}] MCU flash failed: {res.stderr}")
            return success
        except Exception as e:
            logger.error(f"[Slot {self.slot_id}] Flashing error: {e}")
            return False
        finally:
            time.sleep(0.5)
            self.connect()

    def reset(self, hard: bool = False) -> bool:
        if hard:
            logger.info(f"[Slot {self.slot_id}] Performing HARD reset on MCU via relay...")
            self.disconnect()
            self.relay.power_cycle(off_duration_sec=1.0)
            time.sleep(0.5)
            return self.connect()
        else:
            logger.info(f"[Slot {self.slot_id}] Performing SOFT reset on MCU via DTR/RTS pulse...")
            if not self.ser or not self.ser.is_open:
                if not self.connect():
                    return False
            try:
                # Pulse DTR/RTS (มักต่อกับขา Reset/NRST)
                self.ser.dtr = True
                self.ser.rts = True
                time.sleep(0.1)
                self.ser.dtr = False
                self.ser.rts = False
                time.sleep(0.2)
                self.ser.reset_input_buffer()
                return True
            except Exception as e:
                logger.error(f"[Slot {self.slot_id}] Soft reset failed: {e}")
                return False

    def send_cmd(self, cmd: str, timeout: float = 2.0) -> str:
        """ส่งคำสั่ง Serial เข้าบอร์ด MCU"""
        if not self.is_connected() and not self.connect():
            return ""

        try:
            self.ser.reset_input_buffer()
            self.ser.write(f"{cmd}\r\n".encode())
            start = time.time()
            lines = []
            while (time.time() - start) < timeout:
                line = self.ser.readline().decode(errors="ignore").strip()
                if line:
                    lines.append(line)
                    if line.endswith("OK") or line.endswith("ERR") or line.startswith("{"):
                        break
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"[Slot {self.slot_id}] Serial send_cmd failed: {e}")
            return ""

    def read_telemetry(self) -> Dict[str, Any]:
        """อ่านข้อมูล Telemetry จาก MCU (พยายามแปลงจาก JSON หาก MCU ตอบเป็น JSON)"""
        raw = self.send_cmd("status", timeout=1.0)
        telemetry = {"slot_id": self.slot_id, "dut_type": "mcu", "raw": raw}
        try:
            parsed = json.loads(raw)
            telemetry.update(parsed)
        except Exception:
            pass
        return telemetry

    def is_healthy(self) -> bool:
        return self.connect()
