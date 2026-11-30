/**
 * @file kr260_pwm_receiver.h
 * @brief Backward-compatibility wrapper mapping legacy kr260_pwm_* to generic dut_pwm_*
 */

#ifndef KR260_PWM_RECEIVER_H_
#define KR260_PWM_RECEIVER_H_

#include "dut/dut_pwm_receiver.h"

#ifdef __cplusplus
extern "C" {
#endif

static inline int kr260_pwm_receiver_init(void) {
    return dut_pwm_receiver_init();
}

static inline float kr260_pwm_get_duty_cycle(void) {
    return dut_pwm_get_duty_cycle();
}

static inline uint32_t kr260_pwm_get_frequency_hz(void) {
    return dut_pwm_get_frequency_hz();
}

static inline bool kr260_pwm_is_signal_active(void) {
    return dut_pwm_is_signal_active();
}

#ifdef __cplusplus
}
#endif

#endif /* KR260_PWM_RECEIVER_H_ */
