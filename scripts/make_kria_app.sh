#!/usr/bin/env bash
# ==============================================================================
# Script: make_kria_app.sh
# Purpose: Validates Vivado XSA, generates Kria KR260 Package (.bit.bin, .dtbo, shell.json)
# Usage: ./scripts/make_kria_app.sh [path-to-xsa] [app-name] [output-dir]
# ==============================================================================
set -euo pipefail

# ------------------------------------------------------------------------------
# 1. Configuration & Default Paths
# ------------------------------------------------------------------------------
HW_DIR="${1:-bit}"
APP_NAME="${2:-kr260_app}"
OUTPUT_DIR="${3:-bit/package}"

echo "=================================================================="
echo "  KRIA KR260 PACKAGE BUILDER"
echo "  Target App Name : ${APP_NAME}"
echo "  Output Directory: ${OUTPUT_DIR}"
echo "=================================================================="

# ------------------------------------------------------------------------------
# 2. Strict Validation Gate (Prevent file accumulation / naming chaos)
# ------------------------------------------------------------------------------
echo "=== [Step 1/5] Validating Hardware Directory: ${HW_DIR} ==="

if [ -f "${HW_DIR}" ]; then
    # Direct XSA file passed
    XSA_FILE="${HW_DIR}"
else
    # Directory passed, check for XSA files
    if [ ! -d "${HW_DIR}" ]; then
        echo "❌ [ERROR] Hardware directory '${HW_DIR}' does not exist!"
        exit 1
    fi

    # Count all .xsa files in the directory
    XSA_COUNT=$(find "${HW_DIR}" -maxdepth 1 -name "*.xsa" 2>/dev/null | wc -l)

    if [ "${XSA_COUNT}" -eq 0 ]; then
        echo "❌ [ERROR] No .xsa file found in '${HW_DIR}/'!"
        echo "   Please export your Vivado hardware design to '${HW_DIR}/design_1_wrapper.xsa'."
        exit 1
    elif [ "${XSA_COUNT}" -gt 1 ]; then
        echo "❌ [ERROR] Multiple .xsa files detected (${XSA_COUNT} files) in '${HW_DIR}/':"
        find "${HW_DIR}" -maxdepth 1 -name "*.xsa"
        echo "   👉 RULE: Exactly 1 .xsa file is permitted to prevent version desynchronization."
        echo "   Please remove stale .xsa files from git and re-commit."
        exit 1
    fi

    XSA_FILE=$(find "${HW_DIR}" -maxdepth 1 -name "*.xsa" | head -n 1)
fi

echo ">> Verified single XSA file: ${XSA_FILE}"

# ------------------------------------------------------------------------------
# 3. Environment & Toolchain Setup
# ------------------------------------------------------------------------------
echo "=== [Step 2/5] Setting up Xilinx Tools Environment ==="

if ! command -v bootgen &> /dev/null || ! command -v xsct &> /dev/null; then
    echo ">> Sourcing Xilinx Vitis / Vivado settings..."
    # Search common installation locations
    for settings in /tools/Xilinx/Vitis/*/settings64.sh /opt/Xilinx/Vitis/*/settings64.sh /tools/Xilinx/Vivado/*/settings64.sh /opt/Xilinx/Vivado/*/settings64.sh; do
        if [ -f "$settings" ]; then
            echo "   Found: $settings"
            # shellcheck disable=SC1090
            source "$settings" 2>/dev/null || true
            break
        fi
    done
fi

if ! command -v bootgen &> /dev/null; then
    echo "❌ [ERROR] 'bootgen' command not found. Ensure Xilinx Vivado/Vitis is installed."
    exit 1
fi
if ! command -v xsct &> /dev/null; then
    echo "❌ [ERROR] 'xsct' command not found. Ensure Xilinx Vitis is installed."
    exit 1
fi
if ! command -v dtc &> /dev/null; then
    echo "❌ [ERROR] 'dtc' (Device Tree Compiler) not found. Install with: sudo apt install device-tree-compiler"
    exit 1
fi

WORK_DIR="build_${APP_NAME}"
rm -rf "${WORK_DIR}" "${OUTPUT_DIR}"
mkdir -p "${WORK_DIR}/extracted" "${WORK_DIR}/dts" "${OUTPUT_DIR}"

# ------------------------------------------------------------------------------
# 4. Extract Bitstream & Convert to .bit.bin (bootgen)
# ------------------------------------------------------------------------------
echo "=== [Step 3/5] Extracting Bitstream and Converting to .bit.bin ==="
unzip -q -o "${XSA_FILE}" -d "${WORK_DIR}/extracted"

BIT_FILE=$(find "${WORK_DIR}/extracted" -name "*.bit" | head -n 1)
if [ -z "${BIT_FILE}" ]; then
    echo "❌ [ERROR] No .bit bitstream found inside ${XSA_FILE}!"
    echo "   Ensure 'Include bitstream' was checked when exporting Hardware in Vivado."
    exit 1
fi
echo ">> Found Bitstream: ${BIT_FILE}"

cat << BIF_EOF > "${WORK_DIR}/bitstream.bif"
all: {
    [destination_device=pl] ${BIT_FILE}
}
BIF_EOF

bootgen -image "${WORK_DIR}/bitstream.bif" -arch zynqmp -process_bitstream bin -w
BIN_FILE=$(find "${WORK_DIR}/extracted" -name "*.bit.bin" -o -name "*.bin" | grep -v bif | head -n 1)

if [ -z "${BIN_FILE}" ] || [ ! -f "${BIN_FILE}" ]; then
    echo "❌ [ERROR] Bootgen failed to produce .bit.bin!"
    exit 1
fi

cp "${BIN_FILE}" "${OUTPUT_DIR}/${APP_NAME}.bit.bin"
echo ">> Generated: ${OUTPUT_DIR}/${APP_NAME}.bit.bin ($(du -h "${OUTPUT_DIR}/${APP_NAME}.bit.bin" | cut -f1))"

# ------------------------------------------------------------------------------
# 5. Generate Device Tree Overlay (.dtbo)
# ------------------------------------------------------------------------------
echo "=== [Step 4/5] Generating Device Tree Overlay (.dtbo) ==="
xsct -eval "createdts -hw ${XSA_FILE} -zocl -platform-name ${APP_NAME} -git-branch xlnx_rel_v2022.2 -overlay -compile -out ${WORK_DIR}/dts"

BSP_DIR=$(find "${WORK_DIR}/dts" -type d -name "bsp" | head -n 1)
if [ -z "${BSP_DIR}" ] || [ ! -f "${BSP_DIR}/pl-final.dts" ]; then
    echo "❌ [ERROR] Device tree generator failed to produce pl-final.dts!"
    exit 1
fi

# Preprocess DTS using C Preprocessor to resolve #include directives
cpp -nostdinc -I"${BSP_DIR}" -undef -D__DTS__ -x assembler-with-cpp -P "${BSP_DIR}/pl-final.dts" "${WORK_DIR}/pl-final.pp.dts"

# Compile preprocessed DTS to DTBO
dtc -@ -I dts -O dtb -o "${OUTPUT_DIR}/${APP_NAME}.dtbo" "${WORK_DIR}/pl-final.pp.dts"
echo ">> Generated: ${OUTPUT_DIR}/${APP_NAME}.dtbo ($(du -h "${OUTPUT_DIR}/${APP_NAME}.dtbo" | cut -f1))"

# ------------------------------------------------------------------------------
# 6. Generate shell.json & Final Package Verification
# ------------------------------------------------------------------------------
echo "=== [Step 5/5] Generating shell.json Metadata & Final Verification ==="
cat << JSON_EOF > "${OUTPUT_DIR}/shell.json"
{
  "shell_type": "XRT_FLAT",
  "num_slots": "1"
}
JSON_EOF
echo ">> Generated: ${OUTPUT_DIR}/shell.json"

# Verify that all 3 files exist and are non-empty
for file in "${APP_NAME}.bit.bin" "${APP_NAME}.dtbo" "shell.json"; do
    if [ ! -s "${OUTPUT_DIR}/${file}" ]; then
        echo "❌ [ERROR] Verification failed: ${OUTPUT_DIR}/${file} is missing or empty!"
        exit 1
    fi
done

# Cleanup temporary build folder
rm -rf "${WORK_DIR}"

echo "=================================================================="
echo "  ✅ SUCCESS: Kria App Package Created in: ${OUTPUT_DIR}/"
echo "=================================================================="
ls -lh "${OUTPUT_DIR}"
