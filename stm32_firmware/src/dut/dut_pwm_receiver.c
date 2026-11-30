/**
 * @file dut_pwm_receiver.c
 * @brief Generic PWM receiver driver for any Device Under Test (DUT)
 * @details Uses GPIO Dual-Edge Interrupt and Hardware Cycle Counter for nanosecond precision.
 */

#include "dut_pwm_receiver.h"
#include <zephyr/drivers/gpio.h>
#include <zephyr/logging/log.h>
#include <zephyr/sys/util.h>

LOG_MODULE_REGISTER(dut_pwm, LOG_LEVEL_INF);

/* -------------------------------------------------------------------------- */
/* DeviceTree Specification: Support both dut-pwm and legacy kr260-pwm        */
/* -------------------------------------------------------------------------- */
#if DT_NODE_EXISTS(DT_ALIAS(dut_pwm))
static const struct gpio_dt_spec pwm_gpio = GPIO_DT_SPEC_GET(DT_ALIAS(dut_pwm), gpios);
#elif DT_NODE_EXISTS(DT_ALIAS(kr260_pwm))
static const struct gpio_dt_spec pwm_gpio = GPIO_DT_SPEC_GET(DT_ALIAS(kr260_pwm), gpios);
#else
#error "DeviceTree alias 'dut-pwm' or 'kr260-pwm' must be defined in app.overlay!"
#endif

static struct gpio_callback pwm_cb_data;

/* State variables for PWM measurement */
static volatile uint32_t g_last_rising_cycle = 0;
static volatile uint32_t g_high_time_cycles = 0;
static volatile uint32_t g_period_cycles = 0;
static volatile uint32_t g_last_edge_uptime_ms = 0;

static volatile float    g_current_duty_cycle = 0.0f;
static volatile uint32_t g_current_frequency_hz = 0;
static volatile bool     g_signal_active = false;

static struct k_spinlock g_pwm_lock;

/* -------------------------------------------------------------------------- */
/* ISR: Dual-Edge Capture                                                     */
/* -------------------------------------------------------------------------- */
static void pwm_gpio_callback(const struct device *dev, struct gpio_callback *cb, uint32_t pins)
{
    ARG_UNUSED(dev);
    ARG_UNUSED(cb);
    ARG_UNUSED(pins);

    uint32_t now_cycles = k_cycle_get_32();
    int pin_val = gpio_pin_get_dt(&pwm_gpio);

    k_spinlock_key_t key = k_spin_lock(&g_pwm_lock);

    g_last_edge_uptime_ms = k_uptime_get_32();
    g_signal_active = true;

    if (pin_val > 0) {
        // --- Rising Edge ---
        if (g_last_rising_cycle != 0) {
            uint32_t period = now_cycles - g_last_rising_cycle;
            if (period > (sys_clock_hw_cycles_per_sec() / 100000)) {
                g_period_cycles = period;
                if (g_period_cycles > 0 && g_high_time_cycles <= g_period_cycles) {
                    g_current_duty_cycle = (float)g_high_time_cycles / (float)g_period_cycles;
                    g_current_frequency_hz = sys_clock_hw_cycles_per_sec() / g_period_cycles;
                }
            }
        }
        g_last_rising_cycle = now_cycles;
    } else {
        // --- Falling Edge ---
        if (g_last_rising_cycle != 0) {
            uint32_t high_time = now_cycles - g_last_rising_cycle;
            g_high_time_cycles = high_time;
        }
    }

    k_spin_unlock(&g_pwm_lock, key);
}

/* -------------------------------------------------------------------------- */
/* Watchdog Thread: Detect DC Low (0%) or DC High (100%)                       */
/* -------------------------------------------------------------------------- */
#define WATCHDOG_STACK_SIZE 512
#define WATCHDOG_PRIORITY   9

static void pwm_watchdog_thread_entry(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1);
    ARG_UNUSED(p2);
    ARG_UNUSED(p3);

    while (1) {
        k_msleep(50);

        uint32_t now_ms = k_uptime_get_32();
        k_spinlock_key_t key = k_spin_lock(&g_pwm_lock);

        if ((now_ms - g_last_edge_uptime_ms) > 100) {
            g_signal_active = false;
            g_current_frequency_hz = 0;

            int current_level = gpio_pin_get_dt(&pwm_gpio);
            if (current_level > 0) {
                g_current_duty_cycle = 1.0f; // High = 100%
            } else {
                g_current_duty_cycle = 0.0f; // Low = 0%
            }
        }

        k_spin_unlock(&g_pwm_lock, key);
    }
}

K_THREAD_DEFINE(dut_pwm_wd_thread_id, WATCHDOG_STACK_SIZE,
                pwm_watchdog_thread_entry, NULL, NULL, NULL,
                WATCHDOG_PRIORITY, 0, 0);

/* -------------------------------------------------------------------------- */
/* Public APIs                                                                */
/* -------------------------------------------------------------------------- */
int dut_pwm_receiver_init(void)
{
    LOG_INF("Initializing Generic DUT PWM Receiver Driver...");

    if (!gpio_is_ready_dt(&pwm_gpio)) {
        LOG_ERR("PWM Input GPIO device is NOT ready!");
        return -ENODEV;
    }

    int ret = gpio_pin_configure_dt(&pwm_gpio, GPIO_INPUT | GPIO_PULL_DOWN);
    if (ret != 0) {
        LOG_ERR("Failed to configure PWM GPIO pin (err: %d)", ret);
        return ret;
    }

    ret = gpio_pin_interrupt_configure_dt(&pwm_gpio, GPIO_INT_EDGE_BOTH);
    if (ret != 0) {
        LOG_ERR("Failed to configure Dual-Edge Interrupt (err: %d)", ret);
        return ret;
    }

    gpio_init_callback(&pwm_cb_data, pwm_gpio_callback, BIT(pwm_gpio.pin));
    ret = gpio_add_callback(pwm_gpio.port, &pwm_cb_data);
    if (ret != 0) {
        LOG_ERR("Failed to add GPIO callback (err: %d)", ret);
        return ret;
    }

    LOG_INF("Generic DUT PWM Receiver ready on pin %d", pwm_gpio.pin);
    return 0;
}

float dut_pwm_get_duty_cycle(void)
{
    k_spinlock_key_t key = k_spin_lock(&g_pwm_lock);
    float duty = g_current_duty_cycle;
    k_spin_unlock(&g_pwm_lock, key);
    return duty;
}

uint32_t dut_pwm_get_frequency_hz(void)
{
    k_spinlock_key_t key = k_spin_lock(&g_pwm_lock);
    uint32_t freq = g_current_frequency_hz;
    k_spin_unlock(&g_pwm_lock, key);
    return freq;
}

bool dut_pwm_is_signal_active(void)
{
    k_spinlock_key_t key = k_spin_lock(&g_pwm_lock);
    bool active = g_signal_active;
    k_spin_unlock(&g_pwm_lock, key);
    return active;
}
