"""
test_script/dut/detector.py
โมดูล Auto-Detection สำหรับตรวจจับชนิดบอร์ด DUT ที่เสียบอยู่กับพอร์ตแบบอัตโนมัติ
โดยอาศัย USB Vendor ID (VID), Product ID (PID) และ Device Descriptors
ทำให้ไม่ต้องกำหนดกฎ udev rules หรือแก้ไขโค้ดใหม่ทุกครั้งที่มีบอร์ดชนิดใหม่เข้ามา
"""

import os
import socket
import logging
from typing import Dict, Any, Optional
import serial.tools.list_ports

logger = logging.getLogger("hil.dut.detector")

# ตารางฐานข้อมูล VID/PID ของบอร์ดและ Debug Probe ยอดนิยม
PROBE_DATABASE = {
    # STMicroelectronics (ST-Link V2, V2-1, V3)
    0x0483: {
        "subtype": "stm32",
        "flasher": "stm32programmer",
        "dut_type": "mcu",
        "name": "STMicroelectronics STM32 / ST-Link",
    },
    # Espressif Systems (ESP32-S2/S3/C3 Native USB / CP210x / CH340 on devkits)
    0x303A: {
        "subtype": "esp32",
        "flasher": "esptool",
        "dut_type": "mcu",
        "name": "Espressif ESP32 Native USB / JTAG",
    },
    # Raspberry Pi (RP2040 / Pico / Debug Probe)
    0x2E8A: {
        "subtype": "rp2040",
        "flasher": "pyocd",
        "dut_type": "mcu",
        "name": "Raspberry Pi RP2040 / Pico",
    },
    # SEGGER Microcontroller (J-Link / J-Trace)
    0x1366: {
        "subtype": "jlink",
        "flasher": "jlink",
        "dut_type": "mcu",
        "name": "SEGGER J-Link Debug Probe",
    },
    # Silicon Labs (CP2102/CP2104 - มักใช้กับบอร์ด ESP32, NodeMCU, Custom MCU)
    0x10C4: {
        "subtype": "esp32",
        "flasher": "esptool",
        "dut_type": "mcu",
        "name": "Silicon Labs CP210x UART Bridge",
    },
    # WCH QinHeng (CH340/CH341 - บอร์ด Arduino / ESP ทั่วไป)
    0x1A86: {
        "subtype": "mcu",
        "flasher": "esptool",
        "dut_type": "mcu",
        "name": "WCH CH340 Serial Converter",
    },
    # FTDI (FT232R, FT2232H - บอร์ด FPGA JTAG หรือ UART Console)
    0x0403: {
        "subtype": "ftdi",
        "flasher": "openocd",
        "dut_type": "mcu",
        "name": "FTDI USB Serial / JTAG Bridge",
    },
    # NXP Semiconductors (LPC / Kinetis / OpenSDA)
    0x1FC9: {
        "subtype": "nxp",
        "flasher": "pyocd",
        "dut_type": "mcu",
        "name": "NXP LPC / OpenSDA",
    },
}


def detect_device_on_port(port_path: str) -> Dict[str, Any]:
    """
    ตรวจสอบข้อมูล Hardware ของอุปกรณ์ที่ต่ออยู่ที่พอร์ตที่ระบุ (รองรับ Symlink)
    :param port_path: Path พอร์ต เช่น '/dev/hil/slot1_dut' หรือ 'COM3'
    :return: Dict ข้อมูลชนิดบอร์ด, flasher ที่เหมาะสม, และรายละเอียดฮาร์ดแวร์
    """
    real_path = os.path.realpath(port_path) if os.path.exists(port_path) else port_path
    logger.info(f"Scanning hardware probe on: {port_path} (Resolved: {real_path})")

    # ค้นหาใน comports ทั้งหมด
    ports = list(serial.tools.list_ports.comports())
    matched_port = None

    for p in ports:
        # เปรียบเทียบทั้งชื่อเดิม และ real path
        if p.device == port_path or p.device == real_path:
            matched_port = p
            break
        # บน Linux บางครั้ง real_path คือ /dev/ttyACM0 หรือ /dev/ttyUSB0
        if os.path.basename(p.device) == os.path.basename(real_path):
            matched_port = p
            break

    if not matched_port:
        logger.warning(f"No active USB serial found matching {port_path}. Falling back to generic MCU.")
        return {
            "dut_type": "mcu",
            "subtype": "generic",
            "flasher": "pyocd",
            "detected": False,
            "port": port_path,
        }

    vid = matched_port.vid
    pid = matched_port.pid
    manufacturer = matched_port.manufacturer or ""
    description = matched_port.description or ""

    logger.info(f"Found USB Device: VID={hex(vid) if vid else 'None'}, PID={hex(pid) if pid else 'None'}, "
                f"Mfg='{manufacturer}', Desc='{description}'")

    # ตรวจสอบจากฐานข้อมูล VID
    if vid in PROBE_DATABASE:
        info = dict(PROBE_DATABASE[vid])
        info.update({
            "detected": True,
            "port": port_path,
            "real_port": matched_port.device,
            "vid": hex(vid),
            "pid": hex(pid) if pid else None,
            "manufacturer": manufacturer,
            "description": description,
        })
        logger.info(f"Auto-detected DUT: {info['name']} -> Flasher: {info['flasher']}")
        return info

    # ตรวจสอบจาก Manufacturer Keyword หากไม่ตรง VID เป๊ะๆ
    mfg_lower = manufacturer.lower() + " " + description.lower()
    if "stmicro" in mfg_lower or "stlink" in mfg_lower:
        return {"dut_type": "mcu", "subtype": "stm32", "flasher": "stm32programmer", "detected": True, "port": port_path}
    elif "espressif" in mfg_lower or "esp32" in mfg_lower:
        return {"dut_type": "mcu", "subtype": "esp32", "flasher": "esptool", "detected": True, "port": port_path}
    elif "segger" in mfg_lower or "j-link" in mfg_lower:
        return {"dut_type": "mcu", "subtype": "jlink", "flasher": "jlink", "detected": True, "port": port_path}

    # กรณีไม่ทราบชนิดแน่นอน ให้เป็น Generic MCU
    return {
        "dut_type": "mcu",
        "subtype": "generic",
        "flasher": "pyocd",
        "detected": True,
        "port": port_path,
        "vid": hex(vid) if vid else None,
        "pid": hex(pid) if pid else None,
        "description": description,
    }


def probe_lan_service(host: str, port: int = 22, timeout: float = 0.5) -> bool:
    """
    ตรวจสอบว่ามีอุปกรณ์ตอบสนองผ่านสาย LAN บน IP และพอร์ตที่กำหนดหรือไม่ (เช่น Port 22 SSH)
    """
    if not host:
        return False
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def detect_slot_connection(slot_id: int, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Auto-Detect ตรวจจับการเชื่อมต่อของ Slot ว่าผู้ใช้เสียบผ่าน 'USB' หรือ 'สายแลน (LAN)'
    :param slot_id: หมายเลขสล็อต (1, 2, 3...)
    :param config: ข้อมูลคอนฟิกของ Slot (ถ้ามี)
    :return: Dict สรุปสื่อกลาง (medium: 'usb' | 'lan' | 'dual' | 'none') และรายละเอียดอุปกรณ์
    """
    config = config or {}
    usb_port = config.get("serial_port", f"/dev/hil/slot{slot_id}_dut_serial")
    lan_host = config.get("host", f"192.168.10.{100 + slot_id}")
    ssh_port = config.get("port", 22)

    logger.info(f"[Auto-Medium Slot {slot_id}] Probing connection medium: USB={usb_port}, LAN={lan_host}:{ssh_port}")

    # 1. ตรวจสอบฝั่ง USB
    usb_detected = False
    usb_info = {}
    if os.path.exists(usb_port):
        usb_info = detect_device_on_port(usb_port)
        usb_detected = usb_info.get("detected", False)
    else:
        # บน Windows หรือกรณีใช้ชื่อ COM พอร์ตโดยตรง
        for p in serial.tools.list_ports.comports():
            if p.device == usb_port:
                usb_info = detect_device_on_port(usb_port)
                usb_detected = True
                break

    # 2. ตรวจสอบฝั่ง LAN (Port 22 SSH สำหรับ KR260/Linux หรือ Port 5025 SCPI สำหรับ Power Supply)
    lan_detected = probe_lan_service(lan_host, ssh_port, timeout=0.4)
    lan_service = "ssh" if lan_detected else None

    if not lan_detected:
        # ลองสแกนพอร์ตเครื่องมือวัด เช่น SCPI Instrument (Port 5025)
        if probe_lan_service(lan_host, 5025, timeout=0.3):
            lan_detected = True
            lan_service = "scpi_instrument"

    # 3. ประเมินผลสื่อกลาง (Medium)
    if usb_detected and lan_detected:
        medium = "dual"
        logger.info(f"[Slot {slot_id}] Detected DUAL connection (USB Serial + LAN {lan_service})")
        return {
            "medium": "dual",
            "dut_type": "kr260" if "kr260" in str(config.get("type", "")) else "mcu",
            "usb_info": usb_info,
            "lan_host": lan_host,
            "lan_service": lan_service,
            "detected": True,
        }
    elif lan_detected:
        medium = "lan"
        logger.info(f"[Slot {slot_id}] Detected LAN connection on {lan_host}:{ssh_port} (Service: {lan_service})")
        return {
            "medium": "lan",
            "dut_type": "kr260",  # Linux SoC / FPGA Board
            "lan_host": lan_host,
            "lan_service": lan_service,
            "detected": True,
        }
    elif usb_detected:
        medium = "usb"
        logger.info(f"[Slot {slot_id}] Detected USB connection on {usb_port} (Chip: {usb_info.get('subtype')})")
        res = dict(usb_info)
        res["medium"] = "usb"
        return res
    else:
        logger.warning(f"[Slot {slot_id}] No active connection detected (Neither USB on {usb_port} nor LAN on {lan_host})")
        return {
            "medium": "none",
            "dut_type": "mock",
            "detected": False,
            "note": f"Please connect USB to {usb_port} or LAN cable to {lan_host}",
        }

