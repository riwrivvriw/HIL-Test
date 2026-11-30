"""
test_script/dut/factory.py
Factory Pattern สำหรับสร้าง DUT Driver Object ตามชนิดของบอร์ดและ Slot Configuration
"""

from typing import Dict, Any, Type
import logging
from .base_dut import BaseDUT
from .kr260_dut import KR260DUT
from .mcu_dut import MCUDUT
from .detector import detect_device_on_port, detect_slot_connection

logger = logging.getLogger("hil.dut.factory")


class MockDUT(BaseDUT):
    """Mock DUT สำหรับ Cloud CI หรือ Dry-run เมื่อไม่มีฮาร์ดแวร์จริงต่ออยู่"""

    def connect(self) -> bool:
        self.is_initialized = True
        return True

    def disconnect(self) -> None:
        self.is_initialized = False

    def is_connected(self) -> bool:
        return True

    def flash(self, binary_path: str, timeout: float = 60.0) -> bool:
        logger.info(f"[MockDUT Slot {self.slot_id}] Simulated flashing of {binary_path}: SUCCESS")
        return True

    def reset(self, hard: bool = False) -> bool:
        logger.info(f"[MockDUT Slot {self.slot_id}] Simulated reset (hard={hard}): SUCCESS")
        return True

    def send_cmd(self, cmd: str, timeout: float = 2.0) -> str:
        return '{"status": "MOCK_OK", "response": "simulated"}'

    def read_telemetry(self) -> Dict[str, Any]:
        return {"slot_id": self.slot_id, "dut_type": "mock", "state": "RUNNING", "mock": True}

    def is_healthy(self) -> bool:
        return True


class DUTFactory:
    """Factory สำหรับสร้าง DUT Driver ตามชื่อ Type"""

    _registry: Dict[str, Type[BaseDUT]] = {
        "kr260": KR260DUT,
        "fpga": KR260DUT,
        "mcu": MCUDUT,
        "stm32": MCUDUT,
        "esp32": MCUDUT,
        "mock": MockDUT,
    }

    @classmethod
    def register(cls, dut_type: str, dut_class: Type[BaseDUT]) -> None:
        """ลงทะเบียน DUT Driver ชนิดใหม่เพิ่มเติมได้แบบไดนามิก (Extensible Plugin Pattern)"""
        cls._registry[dut_type.lower()] = dut_class
        logger.info(f"Registered custom DUT driver: {dut_type} -> {dut_class.__name__}")

    @classmethod
    def create(cls, dut_type: str, slot_id: int, config: Dict[str, Any] = None) -> BaseDUT:
        """
        สร้าง DUT Driver Instance
        :param dut_type: ชนิดของบอร์ด เช่น 'kr260', 'mcu', 'stm32', 'esp32', 'mock'
        :param slot_id: หมายเลขสล็อต (1, 2, ...)
        :param config: ข้อมูล Configuration จาก slots.json
        """
        config = config or {}

        # ตรวจสอบว่าผู้ใช้สั่งให้ Auto-detect หรือระบุใน slots.json ว่า type: auto หรือไม่
        if dut_type.lower() == "auto" or config.get("type", "").lower() == "auto":
            detected_info = detect_slot_connection(slot_id, config)
            # เติมข้อมูลที่ detect ได้ลง config อัตโนมัติ (แต่ไม่ทับค่าที่ผู้ใช้กำหนดเจาะจงไว้)
            for k, v in detected_info.items():
                if k not in config and v is not None:
                    config[k] = v
            dut_type = detected_info.get("dut_type", "mcu")
            medium = detected_info.get("medium", "unknown")
            logger.info(f"[Auto-Detection Slot {slot_id}] Medium: {medium.upper()}, Assigned DUT type: {dut_type}, Subtype: {config.get('subtype')}, Flasher: {config.get('flasher')}")

        driver_cls = cls._registry.get(dut_type.lower(), MockDUT)
        logger.info(f"Instantiating DUT driver for Slot {slot_id}: {driver_cls.__name__} (type: {dut_type})")
        return driver_cls(slot_id=slot_id, config=config)
