"""
test_script/dut/base_dut.py
Abstract Base Class สำหรับควบคุม Device Under Test (DUT) ทุกประเภท
รองรับทั้ง FPGA (Kria KR260, Zynq), MCUs (STM32, ESP32, NXP), และ Generic Targets
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger("hil.dut.base")


class BaseDUT(ABC):
    """
    คลาสฐาน (Abstract Base Class) สำหรับนิยาม Interface มาตรฐานของ DUT
    เพื่อให้ชุดทดสอบ (Pytest) และ CI/CD ไม่ต้องยึดติดกับชนิดของบอร์ดฮาร์ดแวร์
    """

    def __init__(self, slot_id: int, config: Dict[str, Any]):
        self.slot_id = slot_id
        self.config = config
        self.dut_type = config.get("type", "generic")
        self.is_initialized = False

    @abstractmethod
    def connect(self) -> bool:
        """เปิดการเชื่อมต่อกับ DUT (ผ่าน Serial, SSH, หรือ Debugger)"""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """ปิดการเชื่อมต่อกับ DUT"""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """ตรวจสอบว่าการเชื่อมต่อกับ DUT ยังทำงานอยู่หรือไม่"""
        pass

    @abstractmethod
    def flash(self, binary_path: str, timeout: float = 60.0) -> bool:
        """
        Deploy/Flash โปรแกรมหรือ Bitstream ลงบอร์ด DUT
        :param binary_path: Path ของไฟล์ binary (.bin, .hex, .elf, .xsa, package)
        :param timeout: เวลาสูงสุดในการแฟลช (วินาที)
        :return: True หากสำเร็จ, False หากล้มเหลว
        """
        pass

    @abstractmethod
    def reset(self, hard: bool = False) -> bool:
        """
        สั่ง Reset บอร์ด DUT
        :param hard: True = Hard Reset ผ่าน Relay ตัดไฟ หรือ Reset Pin, False = Soft Reset ทางซอฟต์แวร์
        """
        pass

    @abstractmethod
    def send_cmd(self, cmd: str, timeout: float = 2.0) -> str:
        """
        ส่งคำสั่งเข้าไปยังบอร์ด DUT และอ่านคำตอบกลับมา
        :param cmd: คำสั่ง String (เช่น shell command, AT command, JSON RPC)
        :param timeout: Timeout ในการรอการตอบกลับ
        :return: ข้อความที่บอร์ดตอบกลับมา
        """
        pass

    @abstractmethod
    def read_telemetry(self) -> Dict[str, Any]:
        """
        อ่านข้อมูลสถานะ/Telemetry ปัจจุบันของ DUT เช่น CPU usage, PID state, sensor values
        """
        pass

    @abstractmethod
    def is_healthy(self) -> bool:
        """ตรวจสอบความพร้อมและความสมบูรณ์ของ DUT (Healthcheck)"""
        pass

    def get_slot_id(self) -> int:
        return self.slot_id

    def get_dut_type(self) -> str:
        return self.dut_type

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} [Slot {self.slot_id}] type={self.dut_type}>"
