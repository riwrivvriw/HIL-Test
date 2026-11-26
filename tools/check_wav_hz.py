#!/usr/bin/env python3
"""
WAV Dataset Audio Inspector & Frequency (Hz) Validator
======================================================
Inspects and validates audio sampling rates (Hz), channels, bit depths,
durations, and annotation files across a .wav dataset folder.

Key Capabilities:
- Zero external dependencies (uses standard library `wave`, `struct`, `math`)
- Validates Sampling Rate (Hz / kHz) and Nyquist limits
- Detects bit depth (16-bit, 24-bit, 32-bit PCM)
- Checks matching annotation (.txt) files and event counts
- Optional FFT estimation of dominant frequency (Hz)
- CLI with CSV/JSON export and pass/fail thresholds
"""

import argparse
import csv
import glob
import json
import math
import os
import struct
import sys
import wave
from pathlib import Path


def inspect_wav_file(file_path: str, target_hz: int = None, check_fft: bool = False) -> dict:
    """Inspects a single WAV file and extracts technical audio properties."""
    path_obj = Path(file_path)
    file_size_bytes = path_obj.stat().st_size
    file_size_mb = file_size_bytes / (1024 * 1024)

    result = {
        "filename": path_obj.name,
        "full_path": str(path_obj.resolve()),
        "file_size_mb": round(file_size_mb, 2),
        "is_valid_wav": False,
        "sample_rate_hz": 0,
        "channels": 0,
        "channel_desc": "Unknown",
        "sample_width_bytes": 0,
        "bit_depth": 0,
        "total_frames": 0,
        "duration_sec": 0.0,
        "duration_formatted": "00:00",
        "bitrate_kbps": 0.0,
        "nyquist_hz": 0.0,
        "matching_txt_exists": False,
        "annotation_events_count": 0,
        "hz_status": "UNKNOWN",
        "dominant_hz": None,
        "error_message": "",
    }

    # 1. Inspect with standard library wave module
    try:
        with wave.open(file_path, "rb") as wf:
            result["is_valid_wav"] = True
            result["channels"] = wf.getnchannels()
            result["channel_desc"] = "Mono" if result["channels"] == 1 else ("Stereo" if result["channels"] == 2 else f"{result['channels']}ch")
            result["sample_width_bytes"] = wf.getsampwidth()
            result["bit_depth"] = wf.getsampwidth() * 8
            result["sample_rate_hz"] = wf.getframerate()
            result["total_frames"] = wf.getnframes()
            result["nyquist_hz"] = result["sample_rate_hz"] / 2.0

            if result["sample_rate_hz"] > 0:
                result["duration_sec"] = round(result["total_frames"] / result["sample_rate_hz"], 2)
                mins = int(result["duration_sec"] // 60)
                secs = int(result["duration_sec"] % 60)
                result["duration_formatted"] = f"{mins:02d}:{secs:02d}"

                # Calculate uncompressed PCM bitrate
                result["bitrate_kbps"] = round(
                    (result["sample_rate_hz"] * result["channels"] * result["bit_depth"]) / 1000.0, 1
                )

            # Optional dominant frequency estimation via FFT sample window
            if check_fft and result["total_frames"] > 0:
                result["dominant_hz"] = estimate_dominant_hz(wf, result["sample_rate_hz"], result["sample_width_bytes"])

    except Exception as e:
        result["error_message"] = str(e)
        result["hz_status"] = "ERROR"
        return result

    # 2. Check matching .txt annotation file
    txt_path = path_obj.with_suffix(".txt")
    if txt_path.exists():
        result["matching_txt_exists"] = True
        try:
            with open(txt_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = [line.strip() for line in f if line.strip()]
                result["annotation_events_count"] = len(lines)
        except Exception:
            result["annotation_events_count"] = -1

    # 3. Target Hz check
    if target_hz is not None:
        if result["sample_rate_hz"] == target_hz:
            result["hz_status"] = "PASS"
        else:
            result["hz_status"] = f"MISMATCH ({result['sample_rate_hz']} != {target_hz})"
    else:
        result["hz_status"] = "OK"

    return result


def estimate_dominant_hz(wf: wave.Wave_read, sample_rate: int, sampwidth: int, n_fft: int = 4096) -> float:
    """Estimates dominant frequency peak (Hz) using a pure Python block DFT/FFT on the first chunk."""
    try:
        wf.setpos(0)
        raw_bytes = wf.readframes(n_fft)
        num_samples = len(raw_bytes) // sampwidth
        if num_samples < 256:
            return 0.0

        samples = []
        if sampwidth == 2:  # 16-bit
            fmt = f"<{num_samples}h"
            samples = list(struct.unpack(fmt, raw_bytes[: num_samples * 2]))
        elif sampwidth == 3:  # 24-bit
            for i in range(0, num_samples * 3, 3):
                b = raw_bytes[i : i + 3]
                # sign-extend 24-bit
                val = int.from_bytes(b, byteorder="little", signed=True)
                samples.append(val)
        elif sampwidth == 4:  # 32-bit
            fmt = f"<{num_samples}i"
            samples = list(struct.unpack(fmt, raw_bytes[: num_samples * 4]))
        else:
            return 0.0

        # Run lightweight DFT peak search on sample slice
        N = min(len(samples), 2048)
        samples = samples[:N]
        # Remove DC offset
        mean = sum(samples) / N
        samples = [s - mean for s in samples]

        # Scan frequency bins up to Nyquist
        max_mag = 0.0
        peak_freq = 0.0
        step = max(1, N // 256)
        for k in range(1, N // 2, step):
            real = 0.0
            imag = 0.0
            for n in range(N):
                angle = -2.0 * math.pi * k * n / N
                real += samples[n] * math.cos(angle)
                imag += samples[n] * math.sin(angle)
            mag = math.sqrt(real * real + imag * imag)
            if mag > max_mag:
                max_mag = mag
                peak_freq = (k * sample_rate) / N

        return round(peak_freq, 1)
    except Exception:
        return 0.0


def scan_dataset(directory: str, target_hz: int = None, check_fft: bool = False, recursive: bool = False) -> list:
    """Scans all .wav files in the directory and returns inspection records."""
    pattern = os.path.join(directory, "**", "*.wav") if recursive else os.path.join(directory, "*.wav")
    wav_files = sorted(glob.glob(pattern, recursive=recursive))

    records = []
    for f in wav_files:
        records.append(inspect_wav_file(f, target_hz=target_hz, check_fft=check_fft))
    return records


def print_summary_table(records: list, target_hz: int = None):
    """Renders a structured ASCII table with audio properties and validation results."""
    if not records:
        print("\n[!] No .wav files found in the specified path.")
        return

    print("\n" + "=" * 115)
    print("  AUDIO DATASET SAMPLING FREQUENCY (Hz) & INTEGRITY REPORT")
    print("=" * 115)
    header = f"{'Filename':<25} | {'Rate (Hz)':<10} | {'Channels':<8} | {'Depth':<8} | {'Duration':<10} | {'Size(MB)':<9} | {'Events':<7} | {'Status':<15}"
    print(header)
    print("-" * 115)

    all_passed = True
    total_duration = 0.0
    total_size = 0.0
    sample_rates_found = set()

    for r in records:
        total_duration += r["duration_sec"]
        total_size += r["file_size_mb"]
        sample_rates_found.add(r["sample_rate_hz"])

        if r["hz_status"] not in ("PASS", "OK"):
            all_passed = False

        events_str = str(r["annotation_events_count"]) if r["matching_txt_exists"] else "None"
        row = (
            f"{r['filename'][:25]:<25} | "
            f"{r['sample_rate_hz']:<10} | "
            f"{r['channel_desc']:<8} | "
            f"{r['bit_depth']}-bit{'':<3} | "
            f"{r['duration_formatted']:<10} | "
            f"{r['file_size_mb']:<9.1f} | "
            f"{events_str:<7} | "
            f"{r['hz_status']:<15}"
        )
        print(row)

    print("-" * 115)
    total_mins = int(total_duration // 60)
    total_secs = int(total_duration % 60)
    print(f"Total Files Analyzed : {len(records)}")
    print(f"Total Audio Duration : {total_mins:02d}m {total_secs:02d}s ({total_duration:.1f} seconds)")
    print(f"Total Dataset Size   : {total_size:.2f} MB")
    print(f"Unique Sample Rates  : {', '.join(f'{hz} Hz' for hz in sorted(sample_rates_found))}")

    if target_hz is not None:
        status_msg = "[PASS] All files strictly match target frequency!" if all_passed else "[WARN] Rate mismatch detected!"
        print(f"Target Frequency ({target_hz} Hz) : {status_msg}")
    print("=" * 115 + "\n")


def main():
    default_dataset_path = r"C:\Users\th62034660\Downloads\28595741"

    parser = argparse.ArgumentParser(
        description="Inspect and validate .wav dataset sampling rates (Hz), format, and annotations."
    )
    parser.add_argument(
        "--path",
        "-p",
        default=default_dataset_path,
        help=f"Path to dataset directory (Default: {default_dataset_path})",
    )
    parser.add_argument(
        "--target-hz",
        "-t",
        type=int,
        default=48000,
        help="Expected sampling rate in Hz to validate against (Default: 48000 Hz)",
    )
    parser.add_argument(
        "--recursive",
        "-r",
        action="store_true",
        help="Scan subdirectories recursively",
    )
    parser.add_argument(
        "--fft",
        action="store_true",
        help="Estimate dominant peak frequency (Hz) for each file",
    )
    parser.add_argument(
        "--export-csv",
        type=str,
        default=None,
        help="Save inspection report to a CSV file",
    )
    parser.add_argument(
        "--export-json",
        type=str,
        default=None,
        help="Save inspection report to a JSON file",
    )

    args = parser.parse_args()

    if not os.path.exists(args.path):
        print(f"[ERROR] Specified directory does not exist: {args.path}")
        sys.exit(1)

    print(f">> Scanning audio dataset at: {args.path}")
    records = scan_dataset(args.path, target_hz=args.target_hz, check_fft=args.fft, recursive=args.recursive)

    print_summary_table(records, target_hz=args.target_hz)

    # Optional CSV export
    if args.export_csv:
        csv_file = args.export_csv
        with open(csv_file, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0].keys()))
            writer.writeheader()
            writer.writerows(records)
        print(f"[+] Saved CSV report to: {os.path.abspath(csv_file)}")

    # Optional JSON export
    if args.export_json:
        json_file = args.export_json
        with open(json_file, mode="w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
        print(f"[+] Saved JSON report to: {os.path.abspath(json_file)}")


if __name__ == "__main__":
    main()
