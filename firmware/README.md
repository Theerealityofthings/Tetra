# Firmware drafts

**Drafts. None of this has run on a real chip.** They patch [libhmk](https://github.com/peppapighs/libhmk), an open-source firmware for magnetic keyboards, and follow its GPL-3.0 license. The plan is to use them only to test the first boards, and to write our own firmware for the finished keyboard ([plan](../../software/firmware-and-app-plan.md)). No GPL code may be copied into that.

| Draft | What it does | Checked how |
|---|---|---|
| `scan-drafts/libhmk-board/patches/0001` | Reads the multiplexers in a chosen order | Compiler only |
| `scan-drafts/libhmk-board/patches/0002` | Separate select lines for each half, so one half settles while the other is read | Compiler and a model of the chip |
| `scan-drafts/timer-scan/` | Lets the chip's own hardware run the scan | Compiler and a model of the chip, including 4,400 injected faults |

| Modeled speed | One scan of 36 keys | Scans a second |
|---|---|---|
| Patches 1 and 2 | 42.3 µs | 23,600 |
| Timer scan, same settle time | 40.0 µs | 25,000 |
| Timer scan, shorter settle time | 30.4 µs | 32,900 |

The shorter settle time is a guess until noise is measured on a real board.
