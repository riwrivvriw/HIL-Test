/**
 * @file dut_pwm_receiver.h
 * @brief Generic driver for measuring PWM input from any DUT (MCU, FPGA, SoC)
 * @details Measures duty cycle and frequency with high resolution on STM32H5.
 */

#ifndef DUT_PWM_RECEIVER_H_
#define DUT_PWM_RECEIVER_H_

#include <zephyr/kernel.h>
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief Initialize the generic PWM receiver input for DUT
 * @return 0 on success, negative errno on failure
 */
int dut_pwm_receiver_init(void);

/**
 * @brief Get the current measured PWM duty cycle from DUT
 * @return Duty cycle in range 0.0f (0%) to 1.0f (100%)
 */
float dut_pwm_get_duty_cycle(void);

/**
 * @brief Get the measured PWM frequency from DUT
 * @return Frequency in Hertz (Hz)
 */
uint32_t dut_pwm_get_frequency_hz(void);

/**
 * @brief Check whether an active PWM signal is currently being detected from DUT
 * @return true if signal is active, false if timeout/idle
 */
bool dut_pwm_is_signal_active(void);

#ifdef __cplusplus
}
#endif

#endif /* DUT_PWM_RECEIVER_H_ */
