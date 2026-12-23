# Firmware and settings app: the plan

*Written on 18 December 2026. **None of this exists yet.** The plan uses the present tense for how things should work, and every speed in it is a target or a calculation. It was written for 36 keys; the key plan has since grown to 38.*

## Goals and constraints

Tetra is meant to get its own closed-source firmware and its own configurator app, written from scratch, built first for the lowest key-to-PC latency and then for every feature being editable in the app.

**Targets**

- **Latency:** report the key on the next 8 kHz USB poll after it crosses its trigger point; keyboard-side work under 10 µs per key change.
- **Scan:** all 36 keys at 25,000 scans per second or more, up to about 33,000 once the timer-driven scan is proven on the board.
- **Precision:** per-key position across the 2.8 mm travel, with actuation and rapid trigger set in 0.01 mm steps.
- **Features:** everything Wootility, QMK, ZMK and Vial users expect, all configurable in the app without reflashing (section Feature engine).
- **No drivers:** works on Windows, macOS and Linux as a standard USB keyboard; the app talks to it over a separate configuration channel.

**Constraints**

- **Controller:** Artery AT32F405RCT7-7: Cortex-M4F at 216 MHz, 256 KB flash, built-in high-speed USB.
- **Settings** live in the controller’s own flash; there is no separate memory chip.
- **Clean room:** no code copied from libhmk, hmkconf, QMK or any other GPL project (section Licensing).
- **Plain keys get zero added delay:** a feature that has to wait (combos, tap-hold) delays only the keys it is set on, never the gaming keys.

## Hardware the firmware drives

The firmware reads 36 analog key sensors through 6 multiplexers into one ADC, all on the left half; the right half has no controller and sends its signals over the link cable.

| Part | What it is | Firmware’s job |
| --- | --- | --- |
| Controller | AT32F405RCT7-7, 216 MHz, 12 MHz crystal | Everything below |
| USB to PC (J1) | High-speed USB, PHY on chip | Keyboard reports at 8 kHz, config channel |
| Key sensors | 36 × DRV5055A4 Hall sensors, one under each magnet | Read each as a voltage |
| Multiplexers | 6 × 74HC4051, 3 per half, 6 keys each on inputs 1 to 6 | Step the select lines in the order 1, 3, 2, 6, 4, 5 |
| Select lines, left | PC13, PC14, PC15 | Drive the left half’s 3 muxes |
| Select lines, right | PB0, PC5, PC4, through the link cable | Drive the right half’s 3 muxes |
| Amplifiers | 6 × OPA365, gain 3.14 with offset, one per mux | None (analog) |
| ADC inputs | PA3, PA4, PA5 (left muxes), PA0, PA1, PA2 (right muxes) | 6 conversions per step, 36 per scan |
| Link socket (J2) | USB-C to the right half; 3.3 V switched on when the right half is detected | Report whether the right half is connected |
| SYNC test pad | PB3 | Pulse when a report is queued, for latency measurement |
| BOOT pads | Tweezer pads | Force the chip’s built-in USB update mode |

## Firmware structure and the key pipeline

Hardware runs the scan, and the processor handles each multiplexer step’s 6 readings as soon as they land, so a key change reaches the USB report within microseconds instead of waiting for a main-loop pass.

**The pipeline, per key**

1. **Scan (hardware):** a timer steps the select lines and starts the ADC; DMA writes the 36 readings into memory. No interrupts.
2. **Pick up:** a tight loop watches the DMA position and takes each step’s 6 new readings the moment they arrive.
3. **Filter:** an adaptive filter: light smoothing while the key moves fast, more while it rests, so it adds almost no lag during a press. It replaces libhmk’s fixed average, whose lag is the largest delay in that design.
4. **Position:** calibration turns the reading into a distance from 0 to 2.8 mm, learning each key’s rest and bottom-out values.
5. **Actuation:** actuation point, rapid trigger, continuous rapid trigger, dynamic keystroke, null bind and toggle decide whether the key is down.
6. **Feature engine:** layers, combos, tap-hold and the rest turn key events into keycodes (next section).
7. **Report:** the HID report is updated and queued at once; USB sends it on the next 8 kHz poll.

**Modules**

| Module | Contents |
| --- | --- |
| `drivers` | Clocks, timer-driven scan, ADC and DMA, GPIO, flash, USB through TinyUSB |
| `keys` | Filter, calibration, position, actuation and rapid trigger |
| `engine` | Feature engine and keycode actions |
| `hid` | Keyboard (NKRO), mouse, media and system reports |
| `config` | Settings storage and the app protocol |
| `diag` | Raw reading stream, latency pin, self-test |

**Latency budget (target, not yet measured)**

| Stage | Time |
| --- | --- |
| Sensor response (DRV5055) | about 10 µs |
| Wait until the key is next sampled | 0 to 30 µs |
| Filter, actuation and engine | under 10 µs |
| Wait for the next USB poll | 0 to 125 µs, about 62 on average |
| **Total, key crossing to report on the wire** | **about 90 µs on average** |

## Feature engine

Every feature is data the app edits, run by one engine in a fixed order; keycodes are 16-bit so every feature has room for its own codes.

**Order each key event passes through**

1. Analog behaviour (previous section)
2. Combos: keys pressed together within a time window
3. Tap-hold, chordal hold, tap dance, auto shift: decide tap or hold, holding the key’s event until decided
4. Layer lookup: the keycode on the highest active layer
5. Keycode actions: one-shot, caps word, leader, repeat, magic, adaptive keys
6. Key overrides, such as Shift + Backspace sending Delete
7. Report

Only steps 2 and 3 can wait, and only for keys configured to use them.

**Features and what the app configures**

| Feature | What it does | Set in the app |
| --- | --- | --- |
| Layers | Up to 8 layers; momentary, toggle, switch to, one-shot, layer lock | Layer count, every key on every layer |
| Profiles | Whole setups switched by a key, for example Typing and Gaming | Up to 4 profiles |
| Per-key analog | Actuation point, rapid trigger, continuous rapid trigger | Per key, in 0.01 mm steps |
| Dynamic keystroke | Up to 4 actions at different depths of one press | Per key |
| Null bind (SOCD) | Two opposing keys resolve to one: last wins, deeper wins, neutral | Key pairs and rule |
| Toggle | Tap to latch, hold for normal | Per key |
| Tap-hold | Tap for one key, hold for another (home-row mods, layer-tap) | Keys, hold time, quick-tap rules |
| Chordal hold | A home-row mod acts as a modifier only with a key from the other hand | On or off, which keys count as left or right |
| Combos | Two or more keys together send something else | Up to 32 combos, keys, output, time window |
| Adaptive keys | The previous key changes what this key sends, for example M then H sends MB; adaptive swaps exchange two keys right after a given key | Up to 64 rules: previous key, this key, output, time limit |
| Magic key | Sends a key that depends on the last key typed | A table of last key to output, plus a default |
| Repeat key | Sends the last key again | Which key |
| Tap dance | 1, 2 or 3 taps, or tap then hold, each do something different | Up to 16 tap dances |
| One-shot modifiers and layers | Tap once, applies to the next key | Timeout |
| Caps word | Capitals until the end of the word | Which keys end a word |
| Leader key | Leader then a short sequence triggers an action | Up to 32 sequences |
| Key overrides | A modifier plus a key sends something else | Up to 16 overrides |
| Auto shift | Hold a key a little longer for its shifted version | On or off, hold time, which keys |
| Macros | Recorded sequences of keys and delays | Up to 16 macros |
| Mouse keys | Cursor movement, scroll, buttons | Speed and acceleration |
| Gamepad mode | Keys as analog stick axes and buttons | Mapping per key |

## Settings storage

All settings live in a reserved area at the end of the controller’s flash, written as a log of changed records so a power cut never corrupts them and the flash wears evenly.

- **Reserved area:** 64 KB at the end of flash (exact sector size from the AT32F405 reference manual), split into two halves that take turns.
- **Records:** each setting block (one layer’s keymap, one profile’s analog table, the combo table, and so on) is a record with an id, length, version and checksum. A change appends a new record; the newest valid record wins.
- **Compaction:** when one half fills, the current records are copied to the other half, then the old half is erased. A power cut mid-copy leaves the old half intact.
- **Versioned:** every record type carries a version. New firmware converts old records on first start, so an update never wipes a user’s setup.
- **Live copy:** at start the newest records are loaded into RAM; the key pipeline reads only RAM, never flash.

**Size estimate per profile**

| Block | Size |
| --- | --- |
| Keymap, 8 layers × 36 keys × 2 bytes | 576 B |
| Analog settings, 36 keys × 8 bytes | 288 B |
| Combos, adaptive keys, magic, tap dance, leader, overrides | about 2 KB |
| Macros | about 1 KB |
| **Total** | **about 4 KB** |

Four profiles take about 16 KB, which fits in one 32 KB half with room for the shared settings, calibration and the log’s spare space.

## Keyboard to app protocol

The keyboard shows the PC several standard USB devices plus one private configuration channel, so typing needs no driver and the app never shares a channel with key reports.

**USB interfaces**

| Interface | Purpose | Rate |
| --- | --- | --- |
| Keyboard | All keys at once (NKRO), falls back to 6 keys in BIOS | 8 kHz |
| Mouse, media, system | Mouse keys, volume and media keys, sleep | as needed |
| Gamepad (optional) | Analog stick mode | 8 kHz |
| Configuration | Private channel the app talks to | on demand |

**Messages on the configuration channel**

Each message is one 64-byte report: a command byte, a sequence number, a length, then the payload. The keyboard answers every request with the same sequence number and a status.

| Command | Does |
| --- | --- |
| Hello | Firmware version, protocol version, keyboard model, serial, feature list |
| Read setting | Read a record by id, in chunks |
| Write setting | Write a record by id, in chunks; takes effect at once |
| Save | Write changed records to flash |
| Live keys | Stream every key’s position and actuation state, for the app’s key view, testers and calibration |
| Raw readings | Stream unfiltered readings, for bring-up and diagnostics |
| Calibrate | Start, cancel or reset calibration |
| Reboot to update | Restart into the update mode |

- **Feature list:** the app builds its pages from what the keyboard says it supports, so an older app never sends settings a keyboard can’t use.
- **Protocol version:** a mismatch makes the app offer a firmware update instead of guessing.

## The configurator app

One app, written once, ships two ways: a website for Chrome, Edge and other Chromium browsers, and a desktop app for Windows, macOS and Linux, because Firefox and Safari cannot talk to USB devices from a web page.

- **Website:** uses WebHID, which only Chromium-based browsers support. Nothing to install.
- **Desktop app:** the same interface wrapped in a small native shell (Tauri) with its own USB access. Works with any browser installed, including Firefox users.
- **Brand:** Thee Reality of Things is the company; the app itself is called Tial. The keyboard is Tetra, first drop Release 1.

**Pages**

| Page | What the user does there |
| --- | --- |
| Keymap | Pick a layer, click a key, choose what it sends; drag between layers |
| Actuation and rapid trigger | Set per-key depth and rapid trigger, with a live view of every key’s position |
| Advanced keys | Dynamic keystroke, null bind, toggle, tap-hold and chordal hold |
| Combos | Add, edit and test combos |
| Adaptive keys and magic | Rule tables for adaptive keys, the magic key and repeat |
| Tap dance, leader, overrides | One table each |
| Macros | Record or type sequences |
| Profiles | Create, rename, copy, export and import whole setups as files |
| Calibration and diagnostics | Recalibrate, see raw readings and noise per key |
| Firmware update | Check the version, update in one click |

Like Wootility, the app also has a first-run onboarding, an actuation and null-bind tester, and a demo mode that runs without a keyboard.

## Bootloader and updates

Updates use the controller’s built-in USB update mode, which lives in read-only memory, so no bad update can ever stop a keyboard from being recovered.

1. The app sends Reboot to update; the keyboard restarts into the built-in update mode.
2. The app writes the new firmware over USB and checks it.
3. The keyboard restarts on the new firmware; versioned settings carry over.
4. If anything fails, bridging the BOOT tweezer pads forces the update mode and the app reflashes.

- **First version:** firmware files from our website, flashed by the app.
- **Later:** our own small bootloader that only accepts firmware signed by Thee Reality of Things, so a customer cannot load a tampered file by accident. The built-in mode stays as the last-resort recovery.
- **To confirm on the board:** which USB port the chip’s built-in update mode uses on the AT32F405 (high-speed or full-speed), and its exact protocol.

## Testing

Most of the firmware is built and tested on a PC before the boards arrive; only the drivers need the real board.

| Layer | How it is tested | Needs the board |
| --- | --- | --- |
| Feature engine | Unit tests on the PC: scripted key presses in, expected reports out, with timing | No |
| Filter, calibration, actuation | Recorded or simulated sensor traces in, key states and delays out | No |
| Timer-driven scan | The existing cycle-level chip model, extended to the new code | No |
| Settings storage | Simulated flash with power cuts at every write step | No |
| App protocol | The app talking to a PC build of the firmware | No |
| Drivers and USB | Bring-up on the first boards | Yes |
| Latency | SYNC pad and a USB analyzer or a high-speed camera, key press to report | Yes |
| Noise | Raw reading stream at rest, per key | Yes |

**Bring-up order on the first board**

1. USB enumerates, raw readings stream to the PC
2. All 36 keys move their readings when pressed, right half included
3. Calibration and actuation work
4. Report latency measured and compared with the budget above
5. Settings survive unplugging

## Licensing, clean-room rules and sale requirements

The firmware and app stay closed source by using only permissively licensed parts and writing everything else fresh from datasheets and our own design.

**Parts we build on**

| Part | License | Use |
| --- | --- | --- |
| TinyUSB | MIT | USB stack |
| Artery AT32F405 firmware library | Artery’s own license, allows use in products on their chips | Chip registers and startup |
| CMSIS | Apache 2.0 | Cortex-M core support |
| Tauri (desktop app shell) | MIT or Apache 2.0 | App packaging |

**Clean-room rules**

- No code from libhmk, hmkconf, QMK, Vial or any other GPL project is copied, translated or pasted in. Permissive code (ZMK, littlefs, Unity) may be used with its copyright notice kept.
- Features are written from their behaviour (what the user sees), not from another project’s source.
- Our own earlier work on Tetra’s scan (the select order, split groups, timer-driven scan design) is our design; it is rewritten fresh, since the draft patches sit inside libhmk’s GPL files.
- Every outside library is listed with its license in the repository.

**Before selling**

- **USB vendor and product ID:** the current 0xAB50 / 0xAB36 are placeholders; buy a vendor ID from USB-IF, or a product ID under a vendor that resells them.
- **FCC Part 15** (US) and **CE** (EU) for the keyboard as a digital device.
- **Health wording:** “designed to reduce strain” rather than “prevents hand damage”, which is a medical claim.

## Lessons from Wooting

Wooting’s lead comes as much from its app, ready-made defaults and analog ecosystem as from raw speed, so Tetra copies those habits while keeping its own code ([what influences speed](https://wooting.io/post/what-influences-keyboard-speed), [Wootility 5.3.0](https://wooting.io/wootility/changelogs/5.3.0), [Analog SDK](https://github.com/WootingKb/wooting-analog-sdk)).

| What Wooting does | What Tetra takes from it |
| --- | --- |
| Treats latency as a chain (key travel, scan, processing, USB polling, PC) and measures with an oscilloscope, not PC tools | Measure with the SYNC pad and a scope; publish press **and** release latency |
| Reviewers found rapid trigger speed is set by key release latency ([RTINGS](https://www.rtings.com/keyboard/learn/research/rapid-trigger)) | Release goes through the same zero-wait path as press; release latency gets its own test |
| Tachyon mode turns off RGB work and some processing to reach 8 kHz | Tetra has no RGB and plain keys never wait, so it is always in its fastest mode; nothing to switch on |
| Focus mode on the Wooting Two scans chosen keys more often | Optional: repeat the scan steps that hold the gaming keys, once noise is measured |
| Switch Selector: a calibration model per switch type, plus spacer and o-ring settings | A position curve measured for the Kailh Star Magnetic Mini, so 0.01 mm settings mean real millimetres; spacer setting later |
| Analog Interface v2 streams each key’s position and actuation state | Live keys stream includes actuation state, for the app’s testers |
| Gamepad polling up to 8 kHz with higher-resolution axes | Gamepad report at 8 kHz, 16-bit axes |
| Mod Tap JIT keeps home-row-mod typing in order | Tap-hold resolves the moment the next key is released, and never reorders letters |
| Four onboard profiles shipped ready: typing, FPS rapid trigger, racing, mixed movement | Ship four tuned profiles; the keyboard is good before the app is opened |
| Web app (PWA) with onboarding, live preview, SOCD and actuation testers, and a demo mode that works without a keyboard | Add onboarding, testers and a demo mode; the demo doubles as a try-it page on the website |
| Frequent firmware and app updates; old firmware must update to keep using the app | Version check on connect, one-click update, settings carried over |
| Open Analog SDK lets games read analog keys natively, through device plugins | Write a Tetra plugin for the Analog SDK so games that support Wooting analog also support Tetra; the SDK is MPL, so our plugin can stay closed |

The plugin is the biggest single win: Tetra joins an existing game ecosystem instead of building one.

## Gamers and alt-layout typists

The two groups want opposite things from the same key: gamers want every key to fire instantly and do one thing; alt-layout typists want keys that wait a moment to decide between two jobs. Tetra serves both by keeping them in separate profiles, switched with one key.

|  | Gamers | Alt-layout typists |
| --- | --- | --- |
| Core feature | Rapid trigger and actuation depth, often only on A and D, with other keys around 1.5 to 2.0 mm ([guide](https://dev.to/nasirazizawan/rapid-trigger-keyboard-settings-for-cs2-and-valorant-start-fast-not-fragile-16gc)) | Home-row mods: Shift, Ctrl, Alt, Super held on the home-row letters ([QMK](https://docs.qmk.fm/tap_hold)) |
| What makes it work | Lowest press and release latency, 8 kHz, continuous rapid trigger | Chordal hold (opposite-hand rule), permissive hold, flow tap; a 250 ms hold time is the common start ([QMK](https://github.com/qmk/qmk_firmware/blob/master/docs/tap_hold.md), [ZSA](https://blog.zsa.io/chordal-hold/)) |
| Keys that change by context | Dynamic keystroke, toggle keys | Repeat key and alt repeat (magic key) ([QMK](https://docs.qmk.fm/features/repeat_key)); adaptive keys from Hands Down ([Hands Down](https://www.sites.google.com/alanreiser.com/handsdown/home/faq)); adaptive swaps, which swap two keys right after a given key, with no extra key needed ([article](https://personal-site-crt.pages.dev/posts/2026-05-18-keyboard-layout-adaptive-swaps/)) |
| Two keys at once | SOCD / snap tap: banned on Valve’s CS2 servers since August 2024, allowed in Valorant ([prosettings](https://prosettings.net/blog/what-is-snap-tap/), [Wooting](https://wooting.io/post/wooting-valorant-guide-in-game-benefits-settings-and-pro-profiles)) | Combos: two keys pressed together type a third |
| Layers | A few, for extra binds | 6 or more on 36 keys; Miryoku puts a layer on each thumb key ([Miryoku](https://peterxjang.com/blog/designing-a-36-key-custom-keyboard-layout.html)) |
| Other | Profiles per game, gamepad mode | Caps word, one-shot mods, auto shift, mouse keys, leader key |
| What breaks it | Any delay on a gaming key; a tap-hold on WASD | Letters coming out of order, mods firing during fast rolls |

**What Tetra does about it**

- **Separate profiles:** a Gaming profile with no dual-function keys, and a Typing profile with home-row mods; one key switches.
- **Gaming layer on 18 keys:** the left half carries a game alone, so the shipped Gaming profile packs binds into layers and dynamic keystroke.
- **SOCD off by default,** with an in-app warning that it gets players kicked from CS2 matches.
- **Typing defaults that don’t misfire:** chordal hold and permissive hold on, 250 ms start, flow tap available, letters never reordered.
- **Adaptive swaps** added to the feature list beside adaptive keys and the magic key, since they need no extra key on 36 keys.

## Open-source code and reference documents

Three permissive projects cover large parts of the plan (power-safe settings storage, a proven tap-hold and combo design, and the adaptive filter), so less has to be invented from scratch. Permissive (MIT, BSD, Apache) code can go into closed firmware as long as its copyright notice ships with it; GPL code cannot.

**Code we can use**

| Project | License | What it gives Tetra |
| --- | --- | --- |
| [littlefs](https://github.com/littlefs-project/littlefs) | BSD-3 | Power-loss-safe, wear-levelled flash storage for microcontrollers, with a PC test suite; can replace our own settings log |
| [ZMK](https://zmk.dev/docs) | MIT | Hold-tap (mod-tap, layer-tap), tap dance, sticky keys, combos, macros, mouse keys; its hold-tap options are the reference for home-row mods |
| [RMK](https://github.com/HaoboGu/rmk) | MIT or Apache 2.0 | A second modern keyboard engine in Rust to compare designs against, with its own app protocol (Rynk) |
| [1€ filter](https://cristal.univ-lille.fr/~casiez/1euro) | BSD-3 implementations | The adaptive filter planned for the pipeline: strong smoothing when a key is still, little lag when it moves, two settings to tune |
| [Unity Test](https://github.com/throwtheswitch/unity) | MIT | C unit tests that run on the PC and on Cortex-M; for the feature engine tests |
| [Artery AT32 firmware libraries](https://github.com/ArteryTek) | BSD-3 for the other AT32 families; check the AT32F402/405 package | Register definitions, drivers and examples |
| [Wooting Analog SDK](https://github.com/WootingKb/wooting-analog-sdk) | MPL 2.0 | Our Tetra plugin, so analog-aware games see Tetra |

**Documents**

| Document | Use |
| --- | --- |
| [AT32F402/405 reference manual](https://www.arterytek.com/download/RM/RM_AT32F402_405_EN_V2.00.pdf) | Every register: ADC, DMA, timers, flash sectors, USB HS |
| [AN0074: improving AT32 ADC accuracy](https://www.arterychip.com/download/APNOTE/AN0074_ADC_Improve_ADC_accuracy_EN_V2.0.0.pdf) | ADC error sources and fixes, including the amplifier before the ADC that Tetra already has |
| [USB HID specifications](https://usb.org/hid) (HID 1.11, HID Usage Tables 1.7) | Keyboard, NKRO, mouse, media and gamepad report formats |
| [TI SLYA093: position sensing in keyboard applications](https://edgeworker.ti.com/lit/pdf/slya093) | TI’s Hall-keyboard notes: sensing range, simulating a key press, bench results |
| [Wootility changelogs](https://wooting.io/wootility/changelogs/5.3.0) | What a mature analog keyboard app offers and how it evolves |

**Not used**

- QMK, Vial and libhmk are GPL; we read their user documentation for feature behaviour, never their source.

**For the next board revision**

- Artery’s newer [AT32F406/F408](https://www.cnx-software.com/2026/09/03/artery-at32f406-and-at32f408-cortex-m4f-mcus-feature-optional-high-speed-usb-otg-phy/) adds an external multiplexer controller that scans mux-connected ADC inputs without the processor, three ADCs, and high-speed USB on the F408. That matches Tetra’s mux design and could raise the scan rate a lot; its reference manual should be checked once published.

## Milestones

Most of the work can start on a PC, so that only the drivers remain when boards arrive.

```mermaid
flowchart LR
  A["PC foundations<br/>feature engine, settings,<br/>app protocol, tests"] --> G{"Boards<br/>arrive"} --> B["Board bring-up<br/>USB, all keys read,<br/>latency and noise measured"] --> C["Core features<br/>adaptive keys, Magic,<br/>combos, layers"] --> D["Full features<br/>tap dance, macros,<br/>gamepad mode"] --> E["Before any sale<br/>signed updates, USB IDs,<br/>FCC and CE, app release"]
```

Core features follow the order asked for: adaptive keys and the magic key first, then combos, then chordal hold and layer actions.

## Open questions

- [ ] App name and branding: decided. The app is Tial, made by Thee Reality of Things.
- [ ] Default layout shipped on Tetra: which keymap, and which home-row mods?
- [ ] Adaptive keys and magic key: which default rules ship, or none?
- [ ] USB IDs: buy a USB-IF vendor ID ($6,000) or a product ID from a reseller?
- [ ] Filter design: settle once real noise is measured on the first boards.
- [ ] Signed updates in the first release, or later?
- [ ] Code hosting: a private GitHub repository for firmware and app?
