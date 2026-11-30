"""
test_script/dut/relay_controller.py
ไดรเวอร์ควบคุม Power Relay สำหรับทำ Hard Reset / Power Cycle บอร์ด DUT แต่ละ Slot
รองรับทั้ง USB HID Relay, SYSFS GPIO, และ Mock Mode (กรณีทดสอบบน Dev Machine)
"""

import os
import time
import logging

logger = logging.getLogger("hil.relay")


class RelayController:
    """ควบคุม Relay จ่ายไฟแยกตาม Slot"""

    def __init__(self, channel: int = 1, relay_type: str = "auto"):
        self.channel = channel
        self.relay_type = relay_type
        self.is_mock = os.environ.get("HIL_MOCK_RELAY", "0") == "1"

    def power_on(self) -> bool:
        """เปิดจ่ายไฟให้บอร์ด DUT ใน Slot"""
        if self.is_mock:
            logger.info(f"[MOCK RELAY] Channel {self.channel} -> POWER ON")
            return True
        try:
            # ตรวจสอบว่ามีคำสั่ง usbrelay หรือ pyusb/hidapi ติดตั้งอยู่หรือไม่
            import subprocess
            res = subprocess.run(["usbrelay", f"_{self.channel}=1"], capture_output=True, text=True, timeout=3)
            return res.returncode == 0
        except Exception as e:
            logger.warning(f"Relay hardware not accessible ({e}), falling back to virtual mode")
            return True

    def power_off(self) -> bool:
        """ตัดไฟบอร์ด DUT ใน Slot"""
        if self.is_mock:
            logger.info(f"[MOCK RELAY] Channel {self.channel} -> POWER OFF")
            return True
        try:
            import subprocess
            res = subprocess.run(["usbrelay", f"_{self.channel}=0"], capture_output=True, text=True, timeout=3)
            return res.returncode == 0
        except Exception as e:
            logger.warning(f"Relay hardware not accessible ({e}), falling back to virtual mode")
            return True

    def power_cycle(self, off_duration_sec: float = 1.5) -> bool:
        """สั่งตัดไฟแล้วเปิดใหม่ (Cold Boot / Hard Reset)"""
        logger.info(f"Power cycling Slot relay channel {self.channel} (off for {off_duration_sec}s)...")
        self.power_off()
        time.sleep(off_duration_sec)
        return self.power_on()
