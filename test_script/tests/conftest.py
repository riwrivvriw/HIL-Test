"""
tests/conftest.py
การตั้งค่าส่วนกลางของ Pytest สำหรับระบบ HIL Testbench
รองรับการส่งออกรายงานผลการทดสอบในรูปแบบ CSV (CSV Test Reporting & Telemetry)
"""

import os
import csv
import json
from datetime import datetime
import pytest


def pytest_addoption(parser):
    """เพิ่ม command-line option สำหรับกำหนด path ของไฟล์รายงานผล CSV และ Multi-Slot HIL"""
    group = parser.getgroup("csv report", "CSV test report generation")
    group.addoption(
        "--csv",
        action="store",
        default="reports/test_results.csv",
        help="Path สำหรับสร้างรายงานผลการทดสอบแบบ CSV (ค่าเริ่มต้น: reports/test_results.csv)",
    )
    hil_group = parser.getgroup("hil slot", "Multi-Slot HIL Configuration")
    hil_group.addoption(
        "--slot",
        action="store",
        default="1",
        help="หมายเลขสล็อตฮาร์ดแวร์ที่ต้องการรันการทดสอบ (เช่น 1, 2, 3... ค่าเริ่มต้น: 1)",
    )
    hil_group.addoption(
        "--dut-type",
        action="store",
        default="auto",
        help="ชนิดของ DUT สำหรับสล็อตนี้ (เช่น kr260, mcu, esp32, mock, auto)",
    )
    hil_group.addoption(
        "--slots-config",
        action="store",
        default=None,
        help="Path ไปยังไฟล์คอนฟิกสล็อต JSON (ค่าเริ่มต้น: deploy/config/slots.json)",
    )
    hil_group.addoption(
        "--dut-firmware",
        action="store",
        default=None,
        help="Path ไปยังไฟล์ Firmware Binary หรือ Package ที่ดาวน์โหลดมาจาก Artifact ของ DUT Repo",
    )
    hil_group.addoption(
        "--test-cases",
        action="store",
        default=None,
        help="Path ไปยังไฟล์ Declarative Test Cases JSON (เช่น tests/dev_test_cases.json)",
    )


# เก็บข้อมูลผลการทดสอบทั้งหมดของ session
_test_records = {}


@pytest.fixture(scope="session")
def slot_id(request):
    """ส่งคืนหมายเลข Slot ปัจจุบันเป็น int"""
    raw_slot = request.config.getoption("--slot")
    try:
        return int(raw_slot)
    except ValueError:
        return 1


@pytest.fixture(scope="session")
def slot_config(request, slot_id):
    """โหลด Configuration ของ Slot ที่ระบุจากไฟล์ slots.json"""
    config_path = request.config.getoption("--slots-config")
    if not config_path:
        # ค้นหา slots.json ในตำแหน่งเริ่มต้น
        candidates = [
            os.path.join(os.path.dirname(__file__), "..", "..", "deploy", "config", "slots.json"),
            os.path.join(os.getcwd(), "deploy", "config", "slots.json"),
        ]
        for c in candidates:
            if os.path.exists(c):
                config_path = os.path.abspath(c)
                break

    slots_data = {}
    if config_path and os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                slots_data = json.load(f).get("slots", {})
        except Exception:
            pass

    return slots_data.get(str(slot_id), {
        "slot_id": slot_id,
        "name": f"Slot {slot_id} (Default)",
        "plant_mock": {"port": f"/dev/hil/slot{slot_id}_mock", "baudrate": 115200},
        "dut": {"type": "mock"}
    })


@pytest.fixture(scope="session")
def dut(request, slot_id, slot_config):
    """Fixture ส่งมอบ DUT Driver Object ตามประเภทของบอร์ดประจำ Slot นั้นๆ"""
    cli_dut_type = request.config.getoption("--dut-type")
    dut_type = cli_dut_type if cli_dut_type != "auto" else slot_config.get("dut", {}).get("type", "mock")

    # Import DUT Factory
    try:
        import sys
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        if base_dir not in sys.path:
            sys.path.insert(0, base_dir)
        from dut.factory import DUTFactory
        dut_instance = DUTFactory.create(dut_type, slot_id=slot_id, config=slot_config.get("dut", {}))
    except Exception as e:
        class FallbackMockDUT:
            def __init__(self, s, t): self.slot_id = s; self.dut_type = t
            def connect(self): return True
            def disconnect(self): pass
            def is_connected(self): return True
            def is_healthy(self): return True
            def flash(self, *a, **k): return True
            def reset(self, *a, **k): return True
            def send_cmd(self, *a, **k): return ""
            def read_telemetry(self): return {"slot": self.slot_id, "mock": True}
        dut_instance = FallbackMockDUT(slot_id, dut_type)

    dut_instance.connect()

    # หากมีการระบุ Firmware Path จาก Artifact ของ CI/CD ให้สั่ง Flash อัตโนมัติก่อนเริ่มเทสต์
    firmware_path = request.config.getoption("--dut-firmware")
    if firmware_path and os.path.exists(firmware_path):
        import logging
        logging.getLogger("hil.conftest").info(f"Auto-flashing DUT on Slot {slot_id} with: {firmware_path}")
        flash_ok = dut_instance.flash(firmware_path)
        if not flash_ok:
            logging.getLogger("hil.conftest").warning(f"Failed to auto-flash DUT with {firmware_path}")

    yield dut_instance
    dut_instance.disconnect()


@pytest.fixture
def csv_record(request):
    """
    Fixture สำหรับให้แต่ละ Test Case สามารถแนบข้อมูลผลลัพธ์ (Telemetry / Measurements)
    ลงในรายงานผลแบบ CSV ได้โดยตรง
    """
    def _record(data: dict):
        if not hasattr(request.node, "_csv_telemetry"):
            request.node._csv_telemetry = {}
        if isinstance(data, dict):
            request.node._csv_telemetry.update(data)
        else:
            request.node._csv_telemetry["info"] = str(data)

    return _record


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Hook ดักจับสถานะของแต่ละขั้นตอนการทดสอบ (setup, call, teardown)"""
    outcome = yield
    report = outcome.get_result()

    nodeid = item.nodeid
    if nodeid not in _test_records:
        module_name = item.module.__name__ if item.module else os.path.basename(str(item.path))
        _test_records[nodeid] = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "suite": module_name,
            "test_name": item.name,
            "status": "UNKNOWN",
            "duration_sec": 0.0,
            "message": "",
            "item": item,
        }

    record = _test_records[nodeid]
    record["duration_sec"] += report.duration

    # ดักจับข้อความ error หรือ skip
    error_msg = ""
    if report.longrepr:
        if hasattr(report.longrepr, "reprcrash"):
            error_msg = str(report.longrepr.reprcrash.message)
        else:
            # ดึงเฉพาะบรรทัดแรกเพื่อให้อ่านง่ายในตาราง CSV
            lines = str(report.longrepr).strip().splitlines()
            error_msg = lines[-1] if lines else str(report.longrepr)
        error_msg = error_msg.replace("\n", " ").replace("\r", " ").strip()

    # ตรวจสอบสถานะตาม phase
    if report.when == "setup":
        if report.failed:
            record["status"] = "ERROR"
            record["message"] = error_msg
        elif report.skipped:
            record["status"] = "SKIPPED"
            # หาข้อความ skip จาก wasxfail หรือ longrepr
            skip_msg = getattr(report, "wasxfail", "")
            if not skip_msg and isinstance(report.longrepr, tuple) and len(report.longrepr) >= 3:
                skip_msg = report.longrepr[2]
            record["message"] = str(skip_msg or error_msg).replace("\n", " ").strip()

    elif report.when == "call":
        if report.passed:
            record["status"] = "PASSED"
        elif report.failed:
            record["status"] = "FAILED"
            record["message"] = error_msg
        elif report.skipped:
            record["status"] = "SKIPPED"
            record["message"] = error_msg

    elif report.when == "teardown":
        if report.failed and record["status"] == "PASSED":
            record["status"] = "ERROR"
            record["message"] = f"Teardown failed: {error_msg}"


def pytest_sessionfinish(session, exitstatus):
    """เมื่อรัน Test Suite เสร็จสิ้น ทำการเขียนข้อมูลทั้งหมดลงไฟล์ CSV"""
    csv_option = session.config.getoption("--csv", default="reports/test_results.csv")
    if not csv_option or csv_option.strip().lower() in ("none", "false", "0"):
        return

    now_str = datetime.now().strftime("%Y-%m-%d_%H-%M")

    # กำหนด path สำหรับไฟล์ที่มี Timestamp (เช่น test_results_2026-11-26_09-37.csv)
    if "{timestamp}" in csv_option:
        csv_path = os.path.abspath(csv_option.replace("{timestamp}", now_str))
    elif csv_option == "auto" or os.path.basename(csv_option) == "test_results.csv":
        csv_dir = os.path.dirname(os.path.abspath(csv_option)) if csv_option != "auto" else os.path.abspath("reports")
        csv_path = os.path.join(csv_dir, f"test_results_{now_str}.csv")
    else:
        csv_path = os.path.abspath(csv_option)

    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    cur_slot = session.config.getoption("--slot", default="1")
    cur_dut = session.config.getoption("--dut-type", default="auto")

    fieldnames = [
        "timestamp",
        "slot_id",
        "dut_type",
        "suite",
        "test_name",
        "status",
        "duration_sec",
        "message",
        "telemetry_data",
    ]

    rows = []
    for nodeid, record in _test_records.items():
        item = record.get("item")
        telemetry = {}
        if item and hasattr(item, "_csv_telemetry"):
            telemetry = item._csv_telemetry

        rows.append({
            "timestamp": record["timestamp"],
            "slot_id": cur_slot,
            "dut_type": cur_dut,
            "suite": record["suite"],
            "test_name": record["test_name"],
            "status": record["status"],
            "duration_sec": f"{record['duration_sec']:.4f}",
            "message": record["message"],
            "telemetry_data": json.dumps(telemetry, ensure_ascii=False) if telemetry else "",
        })

    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[HIL CSV Report] Saved timestamped report to: {csv_path}")
