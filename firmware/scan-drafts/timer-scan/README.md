# Tetra firmware: timer-driven scanning (draft)

**Status: draft. It has been checked by a compiler and in a model of the chip. It has never run on a chip.
It is off unless you switch it on. Do not use it for the first power-up of a board.**

Nothing in the Tetra_v17 order changes. The boards, plates and prints are the same; this is one more optional
firmware patch for later.

## What it does

libhmk with patches 0001 and 0002 scans the 36 sensors with the processor in the loop: for each of the six
multiplexer positions it takes three interrupts (first half converted, second half converted, settle time over),
and inside them it moves the select lines and starts the next conversions. That is 18 interrupts per scan.

With this patch and one line in `config.h`, the chip's own hardware runs the scan:

- timer TMR1 counts one multiplexer position per period and starts the six conversions itself
- the same timer tells the DMA controller when to move the select lines: the left half's lines as soon as the
  left half's three inputs are sampled, the right half's as soon as its three are sampled
- the results go by DMA into a buffer that holds a whole scan (36 readings)

The processor does nothing during a scan. It reads the buffer when it wants a key's value, and once per pass of
its main loop it checks that the hardware is still in step (see "The safety check").

## What it should buy

Model figures and estimates. None of this is measured.

|                                   | Now (0001 + 0002, "delay": 2)        | With the option                      |
|-----------------------------------|--------------------------------------|--------------------------------------|
| One scan of 36 keys               | 42.3 us (23,600 per second)          | 40.0 us (25,000 per second)          |
| Settle time per sensor line       | 4.66 us                              | 4.65 us                              |
| Interrupts per scan               | 18                                   | 0                                    |
| Processor time spent on scanning  | about 350 instructions per position, | about 0.8 us per pass of the main    |
|                                   | roughly 1/4 to 1/3 of all its time   | loop (the in-step check)             |
| When each key is sampled          | moves when another interrupt (USB)   | fixed by the timer, the same every   |
|                                   | is running                           | scan                                 |

The table is at the default settle time, to compare like with like. At that setting the scan itself is only
about 6% faster, because the converter and the settle time set its length, not the processor. With the settle
time the package sets (3000 ns, see "Settings") the scan takes 30.4 us: 32,900 per second.

The larger effect should be the processor time that comes back: libhmk runs its smoothing filter and
its key logic once per pass of the main loop, so a loop that gets a quarter to a third more time reacts sooner.
How much sooner depends on how long a pass really takes, which has to be measured on the board.

## How to try it

Only after a board works with patches 0001 and 0002.

1. In the libhmk folder that already has 0001 and 0002 applied: `git apply 0003-optional-timer-driven-scan.patch`
2. Add the lines from `config_h_addition.txt` to `keyboards/kailh36/config.h`
3. Build and flash as usual

To go back, delete the `#define ADC_MUX_TIMER_SCAN` line and rebuild. The patch can stay applied: without that
line the driver compiles to exactly the same code as before the patch (compared for the stock and the Tetra
configuration).

## What to look for on the board

- **Keys work as before.** If the keyboard shows up on USB but no key does anything, the timer did not start the
  converter the way the patch assumes. The firmware notices this at start-up (no complete scan within about a
  quarter of a second), stops the timer and reports every key as released, so the keyboard stays reachable.
  Delete the line, rebuild, flash.
- **Hold one key and watch the resting readings of all the others** in the configurator (the test already on the
  first-board list). If a reading shifts with the option on and not with it off, the select lines are moving
  while the last input of a half is still being sampled: set `ADC_MUX_TIMER_SCAN_GUARD_NS` to 600.
- **Compare the feel and the latency measurement on the SYNC pad** with the option off and on.

## The safety check

A scan run by hardware has one failure the interrupt-driven scan cannot have: if a conversion start or a select
write were ever lost, the readings would land one position off, and every key would report another key's value
until someone noticed. By design this cannot happen (the period is always longer than the conversions), but the
patch does not rely on that. On every pass of the main loop it reads how many results the converter has stored,
where the timer is, and how many select writes have been made, and checks that they agree. If they do not, it
stops the scan, restarts it from position one and waits for one clean scan before any key is read again.

In the model, 4,400 injected faults (a lost conversion start or a lost select write, 11 runs of 400) were all
found and repaired: in most cases before the main loop read a single wrong value, at worst after 5 passes of
the loop. In every run, 20,000 fault-free passes with interrupts landing in the middle of the check gave no
false alarm.

## What was checked

- Compiler front-end (clang, Cortex-M4 target, libhmk's own warning flags, warnings as errors) in 8
  configurations: stock libhmk, scan order, second select group, split scan, and the timer scan with one group,
  with two groups, with other sample times and with inverted readings. 0 errors, 0 warnings. Two wrong
  configurations are rejected at compile time with a clear message.
- With the option off, the compiled code is identical to the code before the patch.
- The patch applies cleanly to libhmk commit 1d2b2e2 with 0001 and 0002 from Tetra_v17 applied.
- The interrupt-driven scan still behaves as before in its own model (36 keys right, 7.05 us per position).
- A model of the timer, converter, DMA channels and ports, stepped one clock cycle at a time against the real
  driver code (`model/timer_scan_model.c`, results in `model/model_results.txt`):
  - all 36 keys read their own sensor, over about a million samples in the default run
  - no select line moves during any sample; shortest settle 4.60 to 4.76 us, depending on the assumed delays
  - the same with the converter starting 0 to 0.30 us after the timer, DMA writes landing 0 to 0.14 us late,
    sample times of 1.5, 7.5 and 13.5 cycles, settle times down to the converter's limit, main-loop passes of
    15 to 200 us, and a board with only one select group
  - a converter that never starts: the firmware still comes up, with every key released
  - one bug was found on the way, in the model itself (it only checked the first of the six samples per
    position); fixed, and everything above was rerun
- From the chip's reference manual (v2.00): the set/clear register layout the select writes rely on, DMA loop
  mode, DMA channel priority, and the DMA request numbers for the converter and for TMR1.

## What was not checked, and what the patch assumes

The reference manual copy I could reach ends at chapter 13. The timer chapter (15) and the converter chapter
(19) were not readable, so these points rest on the vendor's driver headers and examples and on how this
family of chips usually behaves:

1. The converter accepts TMR1's trigger output, set to "overflow", as its start signal
   (`ADC12_ORDINARY_TRIG_TMR1TRGOUT` in the vendor header).
2. A compare match raises a DMA request although the timer channel drives no pin.
3. Sampling starts within 0.30 us of the timer overflow (the guard). The model shows what happens if it does
   not, and that a larger guard cures it.
4. A DMA channel that is reset and set up again starts from the beginning of its table.
5. TMR1 counts the 216 MHz system clock (true for libhmk's clock setup on this chip).

Also not done: no ARM build, no flash, no measurement. The processor-time figures are estimates from the
compiled instruction count, not measurements. Nothing else in libhmk uses TMR1 or DMA1 channels 2 to 5 today;
a future libhmk version that does would clash with this patch.

## Settings

- `ADC_MUX_TIMER_SCAN`: switches it on.
- `ADC_MUX_TIMER_SCAN_SETTLE_NS` (default 4600): shortest time between a half's select lines moving and its
  first sample. Model figures:

  | Value            | One scan | Scans per second | Estimated leak from a fully pressed neighbour |
  |------------------|----------|------------------|-----------------------------------------------|
  | 4600 (default)   | 40.0 us  | 25,000           | about 0.2 count                               |
  | 3660             | 34.3 us  | 29,100           | about 0.5 count                               |
  | **3000**         | 30.4 us  | **32,900**       | about 1 count                                 |

  `config_h_addition.txt` sets **3000**, to be at or above the 32,000 that commercial boards advertise. It is the
  limit with the default guard: the converter runs almost back to back. The leak figures are estimates (they
  assume the sensor's output holds steady while its 4.7 nF capacitor refills through 220 ohm); a full press is
  about 2,100 counts and the sensor's noise about 6 counts. The hold-one-key test decides whether 3000 stays.
- `ADC_MUX_TIMER_SCAN_GUARD_NS` (default 300): margin after the last sample of a half before its lines move.
- `"delay"` in keyboard.json is not used while the option is on. Leave it at 2.

## Files

- `0003-optional-timer-driven-scan.patch`: the patch (one file, `src/hardware/at32f405xx/analog.c`, 350 lines added)
- `config_h_addition.txt`: the lines for `config.h`
- `model/timer_scan_model.c`: the chip model used for the checks
- `model/model_results.txt`: its output
