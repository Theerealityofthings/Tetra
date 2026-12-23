# Minimal splayed split keyboard PCB (KiCad 8)

> **Superseded (Dec 2026): don't order the Choc boards below.** The keyboard is being redesigned around low-profile magnetic
> (Hall-effect) switches for rapid trigger and 8 kHz: one AT32F405 controller in one half, a passive second half linked by a
> shielded Cat6 cable, and libhmk firmware. The Choc design is kept here for reference.

There are three boards, all fully routed on 2 layers. The typing halves have 17 Kailh Choc v1 hot-swap keys each:
- 4 finger columns of 3 keys, column-staggered and splayed (pinky +8 deg, ring +4, middle 0, index -4) in the Ergogen / Ben Vallack style: pinky dropped, middle finger highest
- a 2-key alt column beside the index finger, centred on the home row
- a straight 3-key thumb row at 15 deg

**Key pitch: 17 x 17 mm**, the tightest pitch that off-the-shelf low-profile keycaps fit. Use **CFX (Chosfox) 16.5 x 16.5 mm Choc v1 keycaps**, which leave 0.5 mm gaps. MBK keycaps (17.5 mm wide) will NOT fit side by side. Columns are as close as the splay allows (17.45 to 18.6 mm apart). Compared with the earlier 18 x 17 mm version, the boards are 7-9% smaller and the index-to-pinky span is 4.4 mm shorter.

**The keyboard to build: `typing_left` + `typing_right`**, two flat boards, each on its own articulating arm.

| Folder | What it is |
|---|---|
| `typing_left/` | Left half (116 x 83 mm) |
| `typing_right/` | Right half (118 x 82 mm) |
| `stick_module/`, `gaming_left/` | **Joystick version, saved for later; not part of this build.** typing_left already has the port (J2) a stick can plug into later; leave it empty. |

## Why it's built this way (ergonomics)
- **Split, each half on its own arm, mounted vertically:** the arms set the split width, height and tent angle. The studies point to 30-60 deg tent as a starting range; go steeper if it feels better.
- **Column stagger and splay:** columns follow finger length (middle highest, pinky lowest) and fan out a little (pinky +8 deg ... index -4 deg), following how the fingers spread as they reach.
- **Small reach:** 17 x 17 mm pitch, the tightest that off-the-shelf keycaps fit; NIOSH-funded studies found 17 mm pitch costs no speed or accuracy. Only 2 inner keys per side, the index finger's weakest direction.
- **Thumbs do the heavy lifting:** a straight 3-key row at 15 deg (space, enter, backspace, shift and the layer keys), so the pinkies never hold modifiers.
- **Light, short-travel switches:** Choc v1 low-profile. Choose light linears (about 35-45 gf); research recommends 0.47 N (about 48 gf) or less.
- **Layout and firmware:** Graphite letter layout, no home-row mods, eager debounce and 1000 Hz polling.
- **Before ordering:** print `layout_1to1_letter.pdf` at 100 % and rest your hands on it. Hand size matters more than any study average.

Each folder holds the KiCad project, a ready-to-upload `*_gerbers_JLCPCB.zip`, a `gerber_check.png` render of those Gerbers, and `*_arm_plate.stl`.

## Hardware
- The top side has only switches, plus the board name between the Pico's pin rows. Hot-swap sockets, the Pico and the link header all go on the back.
- Controller: Raspberry Pi Pico (RP2040) under the board, USB end at the top edge. Every key has its own GPIO (no matrix, no diodes).
  - **Left boards:** mount the Pico with its **chip facing the keyboard PCB**.
  - **Right board:** mount the Pico with its **chip facing away**.
  - This puts the Pico's GPIO-rich pin row next to the keys on both halves. The back silkscreen says which way on each board.
  - On the left half the BOOTSEL button faces the PCB, so flash the very first firmware before you solder that Pico in. After that, QMK's bootmagic lets you reflash without the button.
- J1 split link: 4-pin 2.54 mm header (VSYS, GND, and full-duplex serial). Use a cable wired 1-1, 2-2, 3-3, 4-4. TX and RX already cross because the two boards label them in opposite order. Don't plug or unplug it while USB is connected.
- J2 (typing_left only): 6-pin port for the stick module, on the back between the finger keys and the thumb row: 3V3, GND, X (GP26), Y (GP27), click (GP28), DET (GP19). Use a straight 6-wire cable (1-1 ... 6-6) to the module's J2. The module grounds DET, so the firmware knows whether it is plugged in.
- H1-H3: three M2 mounting holes per board, placed inside the existing outline (no extra board area), clear of every switch, socket and the Pico.
- U2 TMR thumbstick (gaming board only): the footprint is the standard ALPS RKJXV1224005 analog stick, the same pin layout as PS4 DualShock 4 replacement sticks. A **GuliKit TMR joystick for PS4** (sold in pairs; also stocked by iFixit) solders straight in. As on the Azeron thumb module, it sits where the thumb rests (the middle thumb key's spot), turned 15 deg to follow the thumb row, with thumb keys T0 and T2 either side. The X and Y outputs go to GP26 and GP27 (analog inputs), and pressing the stick (click) goes to GP28.
- **JP1-JP4 (stick power, on the back): set these before the first power-up.** A magnetic stick has a small chip inside, so its supply pins can't be swapped the way a plain potentiometer's can. Each jumper connects one end pin of a sensor (X1, X3, Y1, Y3) to either 3V3 (pad marked **V**) or GND (pad marked **G**). Find your stick's VCC and GND pins from the seller's diagram, or by measuring an original stick in a working controller. Then bridge X1 and Y1 one way and X3 and Y3 the other. Left unbridged, the stick is unpowered and safe.
- Before ordering, print `layout_1to1_letter.pdf` at 100 % ("actual size"), check the 50 mm bar, and rest your hands on it. (Page 2, the gaming half, is for the later joystick version.)

## Joystick version (later)
`stick_module/` (a plug-in TMR stick board for typing_left's J2) and `gaming_left/` (a left half with the stick on the board) are kept for a future build. The firmware already detects a stick module on J2; without one, GAME mode is finger WASD. Nothing about them is needed for this keyboard.

## Arm plates (`*/<board>_arm_plate.stl`), for vertical mounting on SmallRig arms
Each half mounts on its own articulating arm (SmallRig 3/8"-16 screw with ARRI locating pins), so the arm sets the tent angle, height and split. Regenerate with `gen/plate_kb.py`.
- **Small on purpose:** the plate is just the hull of the three standoffs and the mount boss (typing_left 67 x 67 mm, typing_right 69 x 47 mm). It is cut away around the Pico, the link header and J2, so all the cables are free.
- **Stack:** the PCB sits 4.5 mm above the plate on three M2 standoffs. That clears the hot-swap sockets and the switch and stick pins. The plate is 4 mm thick and the boss sticks out 10 mm on the arm side, so the total depth behind the PCB is 18.5 mm.
- **Mount:** the boss sits under each board's centre of area, so the half is balanced on the arm. A captive **3/8"-16 hex nut** (9/16" across flats) drops into the boss from the PCB side before the board goes on. The arm screw enters from the arm side through 4 mm of plastic; it can go up to 14 mm into the boss before it reaches the PCB.
- **Locating pins:** two 3 mm holes, 3 mm deep, 9 mm either side of the screw, in the boss face.
- **Hardware:** 3 x M2 x 6 mm pan-head screws per half go through the board into the standoffs, which have self-tapping pilot holes.
- **Printing:** PETG or PLA, 4 walls, 40 % infill. Print boss-down with supports under the plate, or plate-down with supports inside the boss.

## Ordering
1. Upload each board's `<board>/<board>_gerbers_JLCPCB.zip` as a separate PCB in the same JLCPCB cart: 2 layers, FR-4, 1.6 mm, HASL lead-free, any colour (matte black looks best). These zips are generated directly from the board model, with silkscreen text, and are checked by the `gerber_check.png` render. If you edit a board in KiCad, export fresh Gerbers from KiCad instead (**File > Fabrication Outputs > Gerbers** and **Drill Files**).
2. No assembly is needed for the keyboard boards; everything is hand-soldered (sockets, Pico headers, link header).

## Changing the layout
All the geometry is in `gen/layout.py`: per-column home position and splay angle, key pitch, thumb row, Pico position, and the stick position and angle (`STICK`). Then run, in `gen/`:

    python3 gen.py                                    # keyboards: outline, holes, routing, KiCad files
    python3 -c "import gen_stick; gen_stick.main()"   # stick module board
    python3 check.py                                  # independent clearance / connectivity check
    python3 -c "import gen_tp; gen_tp.main()"         # touchpad (re-adds its symbols to lib/keeb.kicad_sym)
    python3 plate_kb.py                               # arm plates
    python3 gerbers.py && python3 render_gerbers.py   # Gerber zips + read-back renders
    python3 figures.py                                # layout pictures + 1:1 printout
    python3 qmk_gen.py && python3 keymap_fig.py       # QMK folders (pins from the boards) + keymap pictures

The scripts check for overlapping keycaps (front) and parts on the back, redraw the smooth outline, place the mounting holes, re-route all three boards, and re-check clearances and connectivity. They need numpy, scipy, scikit-image, opencv, contourpy, matplotlib, pillow and gcc.

## Firmware (QMK)
Ready-made QMK keyboard folders are in `firmware/qmk/keyboards/choc17/` (`typing` and `gaming` builds); see `firmware/qmk/README.md` for building and flashing.
- **Lowest latency:** eager debounce (`sym_eager_pk`, a press is sent on first contact), 1000 Hz USB polling (the Pico's full-speed USB limit), one GPIO per key, full-duplex PIO serial between the halves, and no tap-hold on letters.
- **Builds:** `choc17/typing` (typing_left + typing_right, with or without the stick module) and `choc17/gaming` (gaming_left + typing_right).
- **Base layer: Graphite**, a recent alt layout from the AKL (alt keyboard layouts) community. It's adapted to this board's 3x4 + 2 inner keys: G and V go on the inner keys, Y and K on the right inner keys, `,` and `'` take Graphite's `-` and `/` spots, and Z (the rarest letter) is W + V pressed together.
- **Thumbs:** NAV, Space, Enter | SYM, Backspace, one-shot Shift. On the gaming build the left thumbs are Space, Enter (stick click) and NAV.
- **Other layers:** NAV (arrows, one-shot modifiers, editing), SYM (every symbol, brackets mirrored), NUM (NAV + SYM: F-keys and number pad), and GAME. When a stick is there, GAME puts movement on it (WASD, or an analog gamepad after Stick mode) and the number row and action keys on the fingers, as on an Azeron. With no stick plugged in, GAME is finger WASD instead.
- `keymap_typing.png` and `keymap_gaming.png` show every layer on the real key positions.
- The firmware passed a C syntax check against stand-in headers but hasn't been compiled with QMK itself, so the first `qmk compile` is the real test.

## Pin maps (for QMK `DIRECT_PINS` / `DIRECT_PINS_RIGHT`)

### typing_left

| Key | Pico GPIO |
|---|---|
| A0 | GP3 |
| A1 | GP14 |
| P0 | GP7 |
| P1 | GP10 |
| P2 | GP13 |
| R0 | GP5 |
| R1 | GP9 |
| R2 | GP12 |
| M0 | GP4 |
| M1 | GP6 |
| M2 | GP11 |
| I0 | GP2 |
| I1 | GP8 |
| I2 | GP15 |
| T0 | GP16 |
| T1 | GP17 |
| T2 | GP18 |

Serial: GP0 = TX, GP1 = RX. Link header J1, pins 1 to 4: VSYS, GND, TX, RX.

### typing_right

| Key | Pico GPIO |
|---|---|
| A0 | GP3 |
| A1 | GP14 |
| P0 | GP7 |
| P1 | GP10 |
| P2 | GP13 |
| R0 | GP5 |
| R1 | GP9 |
| R2 | GP12 |
| M0 | GP4 |
| M1 | GP6 |
| M2 | GP11 |
| I0 | GP2 |
| I1 | GP8 |
| I2 | GP15 |
| T0 | GP16 |
| T1 | GP17 |
| T2 | GP18 |

Serial: GP0 = TX, GP1 = RX. Link header J1, pins 1 to 4: VSYS, GND, RX, TX.

### gaming_left

| Key | Pico GPIO |
|---|---|
| A0 | GP3 |
| A1 | GP14 |
| P0 | GP7 |
| P1 | GP10 |
| P2 | GP13 |
| R0 | GP5 |
| R1 | GP9 |
| R2 | GP12 |
| M0 | GP4 |
| M1 | GP6 |
| M2 | GP11 |
| I0 | GP2 |
| I1 | GP8 |
| I2 | GP15 |
| T0 | GP16 |
| T2 | GP17 |

Serial: GP0 = TX, GP1 = RX. Link header J1, pins 1 to 4: VSYS, GND, TX, RX.
TMR stick U2: X out to GP26 (ADC0), Y out to GP27 (ADC1), click to GP28. Supply set by JP1-JP4.

## Parts for one keyboard
- 34 Choc v1 switches and PG1350 hot-swap sockets (33 of each for the gaming build); light linears (about 35-45 gf) suit vertical mounting
- 34 CFX 1u Choc v1 keycaps, 16.5 x 16.5 mm (33 for the gaming build), with homing bumps on the index home keys
- 6 x M2 x 6 mm screws, 2 x 3/8"-16 hex nuts, and the two printed arm plates
- 2 Raspberry Pi Pico boards, with headers
- 2 4-pin headers and a 4-wire cable
- Gaming build: 1 PS4-type TMR stick module (for example GuliKit TMR for DualShock 4) with a stick cap

---

# Thee Reality of Things, Tetra Release 1 (`he_main/`, `he_remote/`): Kailh Star Magnetic Mini, 36 keys

Supersedes the Choc boards above **and** the first magnetic version (17 keys per half, Gateron). Order only these.

## What it is
- 18 keys per half: 4 finger columns of 3, a 3-key alt column beside the index finger, 3 thumb keys. The thumb row hangs off
  the bottom of the index column at the same 0.2 mm cap gap; the controller block is a 22 mm wide vertical stack (USB, power, MCU, muxes, RJ45) right against the alt column.
- Switch: **Kailh Star Magnetic Mini, part CPG1353C01D01-03** (the one with 2300 Gs at full press; 2.8 mm travel).
  The board was designed from that part's drawing: 5.0 mm centre hole, 1.8 mm pegs at (+5,-5)/(-5,+5), magnet 4.5 mm
  below centre. Buy 5-10 first and check one against the plate before ordering boards.
- 15.2 mm key pitch, 15.0 mm printed keycaps 0.2 mm apart. Kailh's drawing gives the 15.00 mm top housing the
  general +/-0.20 mm tolerance: at 15.2 mm, two worst-case switches (15.2 mm) just touch, and the 0.025 mm play in each
  switch's peg holes lets neighbours settle against each other. Measure a few sample switches with calipers before
  ordering; if they come in near 15.0 mm the pitch can go tighter.
- Right half: its electronics (3 muxes + RJ45) are a narrow column beside the alt column. Both RJ45s face the inner
  edges, so the Cat6 cable runs straight across between the halves.
- Four M2 screws per half, at mirror-image spots on both halves: beside the electronics (between the alt column and the
  controller), under the alt column's bottom corner (above the last thumb key), in the free pocket under the
  ring/middle columns by the thumb row, and between the pinky and ring tops (a small bump in the outline). Every screw
  head clears the keycaps and sits fully on the switch plate; every screw has at least 2.3 mm of PCB around it
  (1.7 mm of switch plate at the pinky-top screw), i.e. 150+ N tear-out, more than the printed standoff thread holds.
  The left half's USB-C corner has no screw right at it: unplug by the connector, not by yanking the cable sideways.
- Sensor output filter: each DRV5055 drives its 4.7 nF C0G capacitor through a 220 ohm resistor. TI's datasheet warns
  never to put a capacitor straight on the output (it can oscillate). The RC corner (~150 kHz) is far above the
  sensor's own 20 kHz bandwidth, so it adds no delay; the capacitor is the charge reservoir the mux/ADC sample from.
  Further noise filtering is done in firmware (oversampling), where it can be traded against latency.
- The controller block is tilted 4 degrees to match the index and alt columns (key traces ~10% shorter on the left
  half). Through-hole pins (the RJ45) are kept out from under every switch housing.
- One USB cable: the left half has the controller (AT32F405, 8 kHz, libhmk); the right half is passive and sends its
  raw sensor voltages over a shielded Cat6 cable (< 1.5 m, T568B), scanned in the same loop as the left keys.
  Use a **shielded** (S/FTP or F/UTP) Cat6 cable: the shield is a second ground. Wire pairs: 1-2 SEL0/SEL1,
  3-6 SEL2/+3.3V, 4-5 REM2/GND, 7-8 REM0/REM1 (no analog signal shares a pair with a switching select line).

## Ordering (JLCPCB)
| What | Files | Settings |
|---|---|---|
| Left PCB | `gerbers/he_main_gerbers.zip`, `he_main_bom.csv`, `he_main_cpl.csv` | 4 layers, 1.6 mm, ENIG; assembly on **bottom side**; J2 (RJ45) is through-hole |
| Right PCB | `gerbers/he_remote_gerbers.zip`, `he_remote_bom.csv`, `he_remote_cpl.csv` | same |
| Switch plates | `gerbers/he_main_plate_gerbers.zip`, `gerbers/he_remote_plate_gerbers.zip` | 2 layers, **1.2 mm** FR4, no assembly |
| Arm plates | `he_main/he_main_arm_plate.stl`, `he_remote/he_remote_arm_plate.stl` | JLC3DP, MJF PA12 |
| Keycaps | `keycaps/keycap_15.0mm.stl` x 32, `keycap_15.0mm_homing.stl` x 4 (resin gives the tightest fit) | JLC3DP, MJF PA12 or resin |

- Keep the PCB at **1.6 mm**: Kailh's magnet figures (600 Gs at the sensor through 1.6 mm) match the DRV5055A3 range.
- In JLC's assembly preview, check the rotation of every bottom-side part (sensors, muxes, MCU) before paying.
- Parts not assembled by JLC: switches, keycaps, the Cat6 cable, M2 screws.

## Assembly
1. Clip all switches into the switch plate (plate top sits about 2.3 mm above the PCB), then press the plate onto the PCB
   so the pegs drop into their holes. Switches have no pins; they only need to sit flat.
2. Screw the PCB to the arm plate (4 x M2 self-tapping per half, positions above); the rest posts sit behind the keys (a few are left out over the arm nut pocket).
3. Cat6 from J2 (left) to J2 (right). USB-C on the left half only.

## Firmware (libhmk)
- `firmware/libhmk/kailh36/keyboard.json`: copy into `libhmk/keyboards/`, build, flash over USB. There are no buttons: for the very first flash, bridge test pads
  TP5 (BOOT0) and TP4 (+3V3) with tweezers while plugging in USB; after that, update from the configurator.
- 36 keys: mux select C13/C14/C15; left muxes on A0-A2, right half (over Cat6) on A3-A5.
- Base layer is plain QWERTY + 3 thumbs per side; remap in the libhmk web configurator.
- If keys read backwards on the first plug-in (pressed = released), add `"invert_adc": true` under `analog`. The
  magnet faces the sensor through the board, and which way that reads can only be confirmed on the real switch.
- Resolution: libhmk stores travel in 255 steps, which over 2.8 mm is **0.011 mm per step**. Set actuation and rapid
  trigger in those steps. Real accuracy is set by sensor noise and calibration, not the step size.

# Touchpad (`touchpad/`): 280 x 140 mm gaming pad, 8 kHz

**Status: ready to order.** Checked by `gen/check.py` (0 errors) and by KiCad 10's DRC (0 errors, 0 unconnected; 14 cosmetic
warnings where the Teensy pin labels on the back silkscreen overlap each other).

## Why this size
Aim coaches' rule: one swipe should turn you about 180°. Aimlabs/Voltaic recommend about 50 cm per 360° for CS2 and Valorant,
with no acceleration. 180° at 50 cm/360 is 25 cm of travel, which is 90 % of the 280 mm sensing width. Optional acceleration
can be added in firmware to get full 360s.

## How it works
- **Sensor:** etched into the PCB. 40 drive bars (bottom copper, 7.0 mm pitch, 6.4 mm wide) x 16 sense stripes (top copper,
  8.75 mm pitch, 2 mm wide), guard ring around the edge. A finger sits between ~3 x 2 crossings, and the firmware
  interpolates its position from those.
- **Measurement:** charge transfer, mutual capacitance. Each sense stripe has a 1 k resistor to Teensy pin YA, plus a
  330 pF C0G capacitor between YA and YB. All 16 stripes integrate in parallel while one drive bar is pulsed.
- **Drive:** 5 x 74LVC138 (8 bars each), plus a 6th 74LVC138 that picks the chip. Inputs: TXA0-2 pick the bar, SELA0-2 pick
  the chip, PULSE_N strobes. Bars idle high and are pulsed low.
- **Controller:** Teensy 4.1 (600 MHz, 480 Mbit/s USB, so 8 kHz reports), soldered on headers to the BACK of the right
  strip, chip facing out, USB toward the top edge. Pin map: `touchpad/teensy_pins.txt`.
- **Scan plan (firmware):** a full frame finds the fingers; then region-of-interest rescans of the ~5 bars around each
  finger. The aiming finger is updated at about 2-5 kHz and every report goes out at 8 kHz. Fingers are identified by their
  position relative to the middle finger.
- **Front:** sensor copper only (flat, for the glass). The SMD parts sit in the band below the sensor and the strip to its
  right, outside the glass.

## Ordering (JLCPCB)
- Upload `touchpad/touchpad_gerbers_JLCPCB.zip`, 2 layers, 1.6 mm FR-4, any colour (matte black looks best under glass).
- Turn on **PCB Assembly, top side**, and upload `touchpad/jlc_bom.csv` and `touchpad/jlc_cpl.csv`.
  Parts: 40 x 100R (C17408), 16 x 1k (C17513), 16 x 330 pF C0G (C1815), 6 x 100 nF (C49678), 6 x 74LVC138AD (C6061).
  Check the part previews in the assembly step; rotate any that show up turned.
- Buy separately: Teensy 4.1 (without pins), two 1x24 2.54 mm pin headers, M2 x 6 self-tapping screws (8).

## Cover
1.1-2 mm matte glass (AG-etched), or matte PET film for a cheaper first try, cut to about 284 x 144 mm. Fix it over the
sensor with thin double-sided tape around the edge (no air bubbles in the middle).

## Arm plate (`touchpad/touchpad_arm_plate.stl`)
One piece, 331 x 179 x 15 mm, about 143 g. It's too large for most home printers, so order it from JLC3DP in MJF nylon
PA12 (max 370 x 276 mm). The rib grid supports the whole sensor from behind; the board screws onto the 8 posts with
M2 self-tappers. A 3/8"-16 nut drops into the central hub before the board goes on, and the ARRI pin holes are in the
boss face, like the keyboard plates. The Teensy hangs through the opening at the top right.

## Regenerating
    cd gen && python3 -c "import gen_touchpad; gen_touchpad.main()"   # route (several minutes), writes KiCad + BOM/CPL
    python3 check.py ; python3 gerbers.py touchpad ; python3 plate_tp.py
