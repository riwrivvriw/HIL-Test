"""
test_script/dut/kr260_dut.py
DUT Driver สำหรับบอร์ด Xilinx Kria KR260 Robotics Starter Kit (FPGA / MPSoC)
ควบคุมการทำงานผ่าน SSH, xmutil loadapp สำหรับเปลี่ยน Bitstream, และ Process Control
"""

import subprocess
import time
import json
import logging
from typing import Dict, Any, Optional
from .base_dut import BaseDUT
from .relay_controller import RelayController

logger = logging.getLogger("hil.dut.kr260")


class KR260DUT(BaseDUT):
    """
    Driver สำหรับบอร์ด KR260 รองรับ:
    - เชื่อมต่อผ่าน SSH / Ethernet
    - Hot-reload FPGA Bitstream ด้วย xmutil
    - รัน/ตรวจสอบสถานะ Python App (Insufflator Control / Vitis AI)
    - Hard Reset ผ่าน Relay
    """

    def __init__(self, slot_id: int, config: Dict[str, Any]):
        super().__init__(slot_id, config)
        self.host = config.get("host", "192.168.1.100")
        self.port = config.get("port", 22)
        self.user = config.get("username", "petalinux")
        self.app_dir = config.get("app_dir", "/home/petalinux/app")
        self.app_name = config.get("app_name", "kr260_app")
        relay_channel = config.get("power_relay_channel", slot_id)
        self.relay = RelayController(channel=relay_channel)
        self._connected = False

    def connect(self) -> bool:
        """ทดสอบการเชื่อมต่อ SSH ไปยังบอร์ด KR260"""
        cmd = ["ssh", "-o", "ConnectTimeout=3", "-o", "StrictHostKeyChecking=no",
               "-p", str(self.port), f"{self.user}@{self.host}", "echo 'KR260_ONLINE'"]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            self._connected = (res.returncode == 0 and "KR260_ONLINE" in res.stdout)
            if self._connected:
                logger.info(f"[Slot {self.slot_id}] KR260 connected at {self.host}:{self.port}")
            else:
                logger.warning(f"[Slot {self.slot_id}] Unable to connect to KR260: {res.stderr.strip()}")
            return self._connected
        except Exception as e:
            logger.warning(f"[Slot {self.slot_id}] SSH connect check failed: {e}")
            self._connected = False
            return False

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def flash(self, binary_path: str, timeout: float = 60.0) -> bool:
        """
        Deploy bitstream package ไปยัง KR260 และ reload ด้วย xmutil
        :param binary_path: Directory หรือ Package ที่มี .bit.bin, .dtbo, shell.json
        """
        logger.info(f"[Slot {self.slot_id}] Deploying KR260 package from {binary_path}...")
        # 1. Unload แอพเดิม
        self.send_cmd(f"sudo xmutil unloadapp 2>/dev/null || true")
        # 2. ถ่ายโอนไฟล์ผ่าน SCP (ถ้ามี binary_path จริง)
        if binary_path:
            scp_cmd = ["scp", "-r", "-P", str(self.port), binary_path,
                       f"{self.user}@{self.host}:/lib/firmware/xilinx/{self.app_name}"]
            try:
                subprocess.run(scp_cmd, check=True, timeout=timeout)
            except Exception as e:
                logger.error(f"[Slot {self.slot_id}] SCP deploy failed: {e}")
                return False
        # 3. Load app ใหม่
        res = self.send_cmd(f"sudo xmutil loadapp {self.app_name}")
        logger.info(f"[Slot {self.slot_id}] xmutil loadapp result: {res}")
        return "loaded" in res.lower() or "success" in res.lower()

    def reset(self, hard: bool = False) -> bool:
        if hard:
            logger.info(f"[Slot {self.slot_id}] Performing HARD reset on KR260 via relay...")
            self.relay.power_cycle(off_duration_sec=3.0)
            # รอให้ระบบ Linux บูตขึ้นมาใหม่
            time.sleep(10.0)
            return self.connect()
        else:
            logger.info(f"[Slot {self.slot_id}] Performing SOFT reset on KR260 application...")
            self.send_cmd("pkill -9 -f python3 2>/dev/null || true")
            time.sleep(0.5)
            return True

    def send_cmd(self, cmd: str, timeout: float = 5.0) -> str:
        """ส่งคำสั่ง Shell เข้าไปรันบน KR260 ผ่าน SSH"""
        ssh_cmd = ["ssh", "-o", "ConnectTimeout=3", "-o", "StrictHostKeyChecking=no",
                   "-p", str(self.port), f"{self.user}@{self.host}", cmd]
        try:
            res = subprocess.run(ssh_cmd, capture_output=True, text=True, timeout=timeout)
            return res.stdout.strip()
        except Exception as e:
            logger.error(f"[Slot {self.slot_id}] SSH send_cmd failed: {e}")
            return ""

    def read_telemetry(self) -> Dict[str, Any]:
        """อ่านข้อมูลสถานะของ KR260 (CPU temp, Load, App status)"""
        raw = self.send_cmd("cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null; uptime")
        lines = raw.splitlines()
        temp_c = 0.0
        if lines and lines[0].isdigit():
            temp_c = float(lines[0]) / 1000.0
        return {
            "slot_id": self.slot_id,
            "dut_type": "kr260",
            "online": self.is_connected(),
            "cpu_temp_c": temp_c,
            "uptime_raw": lines[1] if len(lines) > 1 else "",
        }

    def is_healthy(self) -> bool:
        return self.connect()
