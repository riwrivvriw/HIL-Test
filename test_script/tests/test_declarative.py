"""
test_script/tests/test_declarative.py
Declarative JSON Test Engine สำหรับให้ Developer เขียน Test Cases ผ่านไฟล์ JSON
โดยระบบจะแปลงแต่ละรายการใน JSON ให้กลายเป็น "Individual Pytest Case" แยกเดี่ยวๆ อัตโนมัติ
(รองรับการรายงานผลแบบแยกเคสใน Azure DevOps Dashboard, JUnit XML และ CSV)
"""

import os
import json
import time
import pytest
import logging

logger = logging.getLogger("hil.declarative")


def load_declarative_cases(config=None):
    """
    โหลดรายการ Test Cases จากไฟล์ JSON
    ลำดับการค้นหา:
    1. ระบุผ่าน CLI option: --test-cases=<path>
    2. ไฟล์ dev_test_cases.json ในโฟลเดอร์เดียวกัน
    """
    cases_path = None
    if config:
        try:
            cases_path = config.getoption("--test-cases", default=None)
        except Exception:
            pass

    if not cases_path:
        cases_path = os.path.join(os.path.dirname(__file__), "dev_test_cases.json")

    if os.path.exists(cases_path):
        try:
            with open(cases_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception as e:
            logger.error(f"Failed to parse test cases from {cases_path}: {e}")

    return []


def pytest_generate_tests(metafunc):
    """
    Pytest Hook แปลงแต่ละไอเทมใน JSON ให้กลายเป็น Parametrized Test Case เดี่ยวๆ
    ทำให้ในรายงานผลและ Dashboard ขึ้นเป็นชื่อเคสแยกบรรทัดกันชัดเจน
    """
    if "json_case" in metafunc.fixturenames:
        cases = load_declarative_cases(metafunc.config)
        if not cases:
            # Fallback ป้องกัน collection ล้มเหลวเมื่อไม่มีไฟล์
            cases = [{"id": "EMPTY", "name": "No JSON Test Cases Found", "skip": True}]
        ids = [f"{c.get('id', 'TC')}-{c.get('name', 'unnamed').replace(' ', '_')}" for c in cases]
        metafunc.parametrize("json_case", cases, ids=ids)


def test_declarative_case(dut, json_case, csv_record, request):
    """
    ตัวประมวลผล Test Case แบบ Declarative:
    1. อ่านคำสั่ง setup สำหรับ Plant Mock
    2. สั่ง Action ไปที่บอร์ด DUT
    3. รอเวลากำหนด (wait_sec)
    4. ตรวจสอบเงื่อนไขที่คาดหวัง (expect)
    5. บันทึกผลลง CSV Report
    """
    if json_case.get("skip"):
        pytest.skip(json_case.get("name", "Skipped by configuration"))

    case_id = json_case.get("id", "UNKNOWN")
    case_name = json_case.get("name", "")
    logger.info(f"=== Running Declarative Case: [{case_id}] {case_name} ===")

    # -------------------------------------------------------------
    # ขั้นตอนที่ 1: ตั้งค่าจำลองฝั่ง Plant Mock (ถ้ามีระบุ)
    # -------------------------------------------------------------
    plant_setup = json_case.get("plant_setup")
    # ลองหา fixture hil / plant_mock หากมี
    plant_mock = None
    try:
        plant_mock = request.getfixturevalue("hil")
    except Exception:
        pass

    if plant_setup and plant_mock:
        if isinstance(plant_setup, dict):
            cmd = plant_setup.get("cmd")
            if cmd:
                logger.info(f"[{case_id}] Executing plant setup: {cmd}")
                plant_mock.send_cmd(cmd)
        elif isinstance(plant_setup, str):
            plant_mock.send_cmd(plant_setup)

    # -------------------------------------------------------------
    # ขั้นตอนที่ 2: สั่งคำสั่งไปยังบอร์ด DUT (ถ้ามี)
    # -------------------------------------------------------------
    dut_cmd = json_case.get("dut_cmd")
    dut_resp = ""
    if dut_cmd:
        logger.info(f"[{case_id}] Sending command to DUT: {dut_cmd}")
        dut_resp = dut.send_cmd(dut_cmd)

    # -------------------------------------------------------------
    # ขั้นตอนที่ 3: รอให้ฟิสิกส์และระบบฮาร์ดแวร์ทำงาน (Wait)
    # -------------------------------------------------------------
    wait_sec = float(json_case.get("wait_sec", 0.1))
    if wait_sec > 0:
        time.sleep(wait_sec)

    # -------------------------------------------------------------
    # ขั้นตอนที่ 4: อ่านค่า Telemetry จากทั้ง DUT และ Plant Mock
    # -------------------------------------------------------------
    dut_telemetry = dut.read_telemetry()
    plant_telemetry = {}
    if plant_mock:
        try:
            plant_telemetry = plant_mock.send_cmd_json("hil status")
        except Exception:
            pass

    # รวม Telemetry สำหรับตรวจสอบและบันทึกผล
    combined_telemetry = {}
    combined_telemetry.update(plant_telemetry)
    combined_telemetry.update(dut_telemetry)

    # แนบข้อมูลเข้า CSV Record
    csv_record({
        "case_id": case_id,
        "case_name": case_name,
        "dut_resp": dut_resp[:50] if dut_resp else "",
        "pwm_duty": combined_telemetry.get("dut_pwm_duty") or combined_telemetry.get("pump_duty"),
        "pressure": combined_telemetry.get("pressure_kpa"),
        "safety_trip": combined_telemetry.get("dut_safety_tripped") or combined_telemetry.get("kr260_safety_tripped"),
    })

    # -------------------------------------------------------------
    # ขั้นตอนที่ 5: ตรวจสอบเงื่อนไข Assertions ตามที่ Dev เขียนไว้ใน 'expect'
    # -------------------------------------------------------------
    expectations = json_case.get("expect", {})
    errors = []

    # ตรวจสอบ PWM Duty Cycle ขั้นต่ำ
    if "dut_pwm_duty_min" in expectations:
        actual_pwm = combined_telemetry.get("dut_pwm_duty") or combined_telemetry.get("pump_duty", 0.0)
        expected_min = expectations["dut_pwm_duty_min"]
        if actual_pwm < expected_min:
            errors.append(f"PWM Duty too low: actual={actual_pwm}%, expected >= {expected_min}%")

    # ตรวจสอบ PWM Duty Cycle ขั้นสูง
    if "dut_pwm_duty_max" in expectations:
        actual_pwm = combined_telemetry.get("dut_pwm_duty") or combined_telemetry.get("pump_duty", 0.0)
        expected_max = expectations["dut_pwm_duty_max"]
        if actual_pwm > expected_max:
            errors.append(f"PWM Duty too high: actual={actual_pwm}%, expected <= {expected_max}%")

    # ตรวจสอบระบบ Safety Tripped
    if "dut_safety_tripped" in expectations:
        actual_trip = combined_telemetry.get("dut_safety_tripped")
        if actual_trip is None:
            actual_trip = combined_telemetry.get("kr260_safety_tripped", False)
        expected_trip = expectations["dut_safety_tripped"]
        if actual_trip != expected_trip:
            errors.append(f"Safety Trip state mismatch: actual={actual_trip}, expected={expected_trip}")

    # ตรวจสอบความดัน (Pressure)
    if "pressure_min" in expectations:
        actual_p = combined_telemetry.get("pressure_kpa", 0.0)
        if actual_p < expectations["pressure_min"]:
            errors.append(f"Pressure too low: actual={actual_p}, expected >= {expectations['pressure_min']}")

    if "pressure_max" in expectations:
        actual_p = combined_telemetry.get("pressure_kpa", 0.0)
        if actual_p > expectations["pressure_max"]:
            errors.append(f"Pressure too high: actual={actual_p}, expected <= {expectations['pressure_max']}")

    # ตรวจสอบข้อความใน Response ของ DUT
    if "dut_response_contains" in expectations:
        target_str = expectations["dut_response_contains"]
        if target_str not in dut_resp:
            errors.append(f"DUT response missing substring: '{target_str}' not in '{dut_resp}'")

    assert len(errors) == 0, f"[{case_id}] Failures:\n" + "\n".join(errors)
