/*
 * Tetra build settings for libhmk (v15 board) (this file is picked up automatically from the keyboard folder).
 *
 * Smoothing filter: each pass takes 1/8 of the new reading instead of libhmk's default 1/16.
 * v4's amplified sensor signal has ~54% better signal-to-noise than v3, which more than covers the extra
 * noise a lighter filter lets through, and the filtered key position trails the real one about half as long.
 * If resting keys look jittery in the configurator, delete this line to go back to the default (4).
 */
#pragma once

#define MATRIX_EMA_ALPHA_EXPONENT 3

/*
 * Scan order (v7). Every mux has keys on inputs 1-6 only; inputs 0 and 7 are empty on all six muxes.
 * With the patch in firmware/libhmk/patches/ applied, libhmk visits just these six positions, in an order where only
 * one select line changes per step: 36 conversions per scan, none wasted.
 * Without the patch this line is ignored and stock libhmk scans all eight positions; the keyboard works either way.
 */
#define ADC_MUX_SCAN_ORDER {1, 3, 2, 6, 4, 5}

/*
 * Two select groups (v15 board). The left half's muxes are switched by PC13-PC15 (keyboard.json "select"); the link
 * socket, and with it the right half's muxes, by PB0, PC5, PC4. Needs patches/0002: stock libhmk drives one group only,
 * and the right half would not be scanned.
 * ADC_MUX_SPLIT_SCAN: each group is switched as soon as its own three readings are converted and settles while the
 * other three are converted, so the wait in keyboard.json ("delay") is 2 us instead of 4 and a scan takes about 42 us
 * instead of 54 (model figures; each sensor line still gets 4.6 us to settle).
 * Fallback to v14's timing: delete the ADC_MUX_SPLIT_SCAN line and set "delay": 4 in keyboard.json. Both groups then
 * switch together, exactly as on v14.
 */
#define ADC_MUX_SELECT_PORTS_B {GPIOB, GPIOC, GPIOC}
#define ADC_MUX_SELECT_PINS_B {GPIO_PINS_0, GPIO_PINS_5, GPIO_PINS_4}
#define ADC_MUX_SPLIT_SCAN

/*
 * ADC sample time. Default (set by libhmk) is ADC_SAMPLETIME_7_5 = 0.28 us per channel, which v6's 50 MHz amplifiers
 * are fast enough for. Fallback only: if holding one key shifts another key's resting reading by a few counts in the
 * configurator, remove the two slashes below. Cost: about 11 us per full scan.
 */
// #define ADC_NUM_SAMPLE_CYCLES ADC_SAMPLETIME_13_5
