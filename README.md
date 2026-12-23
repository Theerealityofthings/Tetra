# Tetra

*Part of [Thee Reality of Things](https://github.com/Theerealityofthings). Nothing here is for sale or built yet.*

A small split keyboard with magnetic switches, meant to be fast enough for gaming and gentle enough for typing all day. It's part of a larger goal: connecting people with the rest of the world, and using technology in a way that promotes health. The name comes from its four-sided keys.

**Status: designed, not built.** Circuit boards and a case exist as files. They were drawn for an older key plan and have to be redrawn. Nobody has typed on a Tetra.

![Design render of both halves from above](images/tetra-design-top.png)

*Render of the board version 22 case, with simplified keycaps. It has 18 keys per half. The plan has since moved to 19.*

## What I'm aiming for

| | Plan | How sure |
|---|---|---|
| Keys | 19 per half: 16 for the fingers, 3 for the thumb | Follows from the letter layout I'm searching for; final once that is |
| Key arrangement | Row stagger: top and bottom rows shifted half a key toward the pinky | Best or close to best in my stagger tests |
| Key size | 17 × 15 mm, pinky and thumb keys 15 × 15 mm, 0.25 mm between caps | Decided |
| Switch | Kailh Star Magnetic Mini, low profile, 2.8 mm travel | Decided; no sample measured yet |
| Sensing | One Hall sensor under each key | Designed |
| Trigger point | Set anywhere in steps of about 0.01 mm | Real precision depends on noise I haven't measured |
| Speed | 8,000 reports a second, about 90 µs from key to cable on average | Calculated |
| Connection | One USB-C cable to the computer, one between the halves | Designed |
| Case | Machined aluminum, 10.7 mm thick without keycaps, about 115 × 74 mm per half | Designed, to be redrawn |
| Mount | A metal puck with 24 marked angles, [see mounts](mount/README.md) | Designed |

### The new key plan

![The 19 keys on each half](images/key-plan.png)

Because the top and bottom rows sit half a key over, each of their keys lies between two fingers. Either one can press it. That is called alternate fingering, and the letter layout I'm making for Tetra with my program [Troter](https://github.com/Theerealityofthings/Troter) is built around it: if one finger would have to press twice in a row, its neighbor can take one of the keys.

The three thumb keys sit in a straight row directly under the bottom row.

## How it works

```mermaid
flowchart LR
  subgraph R["Right half: no processor"]
    HR["18 Hall sensors"] --> MR["3 multiplexers"] --> AR["3 amplifiers"]
  end
  subgraph L["Left half"]
    HL["18 Hall sensors"] --> ML["3 multiplexers"] --> AL["3 amplifiers"] --> C["Controller<br/>AT32F405, 216 MHz"]
  end
  AR -->|"analog signals over a<br/>full-featured USB-C cable"| C
  C -->|"USB, 8 kHz"| PC["Computer"]
```

*The boards drawn so far, with 18 keys per half.*

- **No delay between halves.** The right half sends raw sensor voltages, so one controller reads all keys in the same pass.
- **Hot-swap.** Switches have no pins. They clip into the plate and nothing is soldered.
- **No debounce wait.** Magnetic sensors don't bounce like metal contacts do.
- **Safe link socket.** The left half powers the cable only when it detects the right half.

| Part | Choice |
|---|---|
| Controller | Artery AT32F405RCT7-7, Cortex-M4F, USB high speed built in |
| Sensors | TI DRV5055A4, one per key, each with a 220 Ω and 4.7 nF filter |
| Multiplexers | 74HC4051, three per half |
| Amplifiers | TI OPA365, gain 3.14 |
| Link socket | Amphenol 12401610E4#2A USB-C, full-featured cable of 1 m or less |
| Boards | 4 layers, 1.2 mm, parts on the back only |

## Pictures

| | |
|---|---|
| ![Boards of versions 20 and 22](images/boards-v20-and-v22.png) | ![Case from below, with the puck](images/tetra-design-back.png) |
| Version 20 (column stagger) above, version 22 (row stagger) below | The case from below, with the mounting puck |
| ![Markings planned for the case](images/case-markings.png) | ![Aluminum keycap shape](images/keycap-aluminium.png) |
| Laser markings planned for the case, on the older version | Sculpted aluminum caps: the outer rows curve toward the home row |

## A computer inside (next step)

I'd like Tetra to give [Simul](https://github.com/Theerealityofthings/simul), my smart glasses project, a faster computer and more battery, all inside the aluminum case, with no add-on on the back. First estimates:

| | Left half | Right half |
|---|---|---|
| Inside | Keyboard controller, computer module, battery | Battery |
| Battery | About 5 Wh | About 7 Wh |

- The candidate computer is a Radxa module with Qualcomm's QCS8550 chip, 36 × 32 mm.
- The case would grow from 10.7 to about 16 mm thick, with about 50 g of batteries in total.
- The case would also be the heatsink, good for about 2 W without a break.
- Typing keeps its own direct path, so keys never wait for the computer.
- Open question: how much computing fits in **both** halves without making them bulky.

These are estimates from the case drawing. A battery next to machined metal and mounting screws needs a review by someone qualified before anything is built.

## Files

| Folder | What is in it |
|---|---|
| [`hardware/boards-v22/`](hardware/boards-v22/) | KiCad files for the row-stagger boards, the newest version |
| [`hardware/boards-v20/`](hardware/boards-v20/) | KiCad files for the column-stagger boards, kept as the best version of that kind |
| [`hardware/case-v22/`](hardware/case-v22/) | Case drawing, laser marking files and the script that makes the 3D models |
| [`hardware/case-release-1/`](hardware/case-release-1/) | STEP models of the older column-stagger case |
| [`hardware/keycaps/`](hardware/keycaps/) | Keycap sizes and the script that makes them |
| [`hardware/generators/`](hardware/generators/) | The Python code that draws and routes the boards |
| [`firmware/`](firmware/README.md) | Scan driver drafts for the open-source libhmk firmware |
| [`software/`](software/README.md) | Plans for my own firmware and Tial, the settings app |
| [`mount/`](mount/README.md) | Holding Tetra on desk arms or thigh straps |
| [`docs/`](docs/README.md) | Design notes for every version, thumb research, order steps |
| [`geminal/`](geminal/README.md) | The first study for Geminal, a later keyboard with six- or eight-sided keys |
| [`earlier-boards/`](earlier-boards/README.md) | Where it started: mechanical switches, a thumbstick, a touchpad |

Please have someone qualified check these files before ordering or building from them. They have passed software checks only.

## Versions of Tetra

Tetra is the family of keyboards with four-sided keys. A version adds a word for what makes it different.

| Name | What it is |
|---|---|
| **Tetra** | Row stagger, 19 keys per half. The one being designed now |
| **Tetra Col** | Column stagger. Board version 20 is the starting point |

A version with a computer and battery inside is also planned. [Geminal](geminal/README.md), with six- or eight-sided keys, would be a separate keyboard and gets its own repository when it has its first board.

## Credits

- [libhmk](https://github.com/peppapighs/libhmk) by peppapighs: open-source firmware for magnetic keyboards. My scan drafts patch it and follow its GPL-3.0 license.
- KiCad's footprint library (CC BY-SA 4.0 with KiCad's exception), used in the board files.

Designed by Yves Glavtcheff with help from Claude, an AI model by Anthropic.
