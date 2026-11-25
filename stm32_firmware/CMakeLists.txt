cmake_minimum_required(VERSION 3.20.0)

# 1. ตรวจสอบการมีอยู่ของ &ucpd1 ใน nucleo_h563zi dtsi (Zephyr 4.5+ มี &ucpd1 แต่เวอร์ชันเก่า/CI ไม่มี)
set(_zephyr_base "${ZEPHYR_BASE}")
if(NOT _zephyr_base)
    set(_zephyr_base "$ENV{ZEPHYR_BASE}")
endif()

if(EXISTS "${_zephyr_base}/boards/st/nucleo_h563zi/nucleo_h563zi-common.dtsi")
    file(READ "${_zephyr_base}/boards/st/nucleo_h563zi/nucleo_h563zi-common.dtsi" _nucleo_dtsi)
    string(FIND "${_nucleo_dtsi}" "&ucpd1" _has_ucpd1)
    if(NOT _has_ucpd1 EQUAL -1)
        list(APPEND DTS_EXTRA_CPPFLAGS "-DHAS_NUCLEO_UCPD1=1")
    endif()
endif()

# 2. ตรวจสอบ pinctrl label สำหรับ I2S2 SDO (i2s2_sdo_pb15 vs spi2_mosi_pb15)
if(EXISTS "${_zephyr_base}/dts/arm/st/h5/stm32h5-pinctrl.dtsi")
    file(READ "${_zephyr_base}/dts/arm/st/h5/stm32h5-pinctrl.dtsi" _h5_pinctrl)
    string(FIND "${_h5_pinctrl}" "i2s2_sdo_pb15" _has_i2s2_sdo)
    if(NOT _has_i2s2_sdo EQUAL -1)
        list(APPEND DTS_EXTRA_CPPFLAGS "-DHAS_I2S2_SDO_PB15=1")
    endif()
endif()

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(hil_stm32_firmware)

target_include_directories(app PRIVATE src)

target_sources(app PRIVATE 
    src/main.c
    src/gi_state_machine.c
    src/audio_leak.c
    src/io_controller.c
    src/kr260/kr260_pwm_receiver.c
)
