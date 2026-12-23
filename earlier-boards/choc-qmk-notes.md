# QMK firmware for the choc17 split keyboard

Two builds; both halves of a keyboard always run the same build:

| Build | Left half | Right half |
|---|---|---|
| `choc17/typing` | typing_left, with or without the plug-in stick module | typing_right |
| `choc17/gaming` | gaming_left (stick on the board) | typing_right |

## Build and flash
1. Install QMK (`pip install qmk`, then `qmk setup`) and copy `keyboards/choc17` into `qmk_firmware/keyboards/`.
2. Flash each half once with its side stored in flash (needed for EE_HANDS):

        qmk flash -kb choc17/typing -km default -bl uf2-split-left     # USB into the left half
        qmk flash -kb choc17/typing -km default -bl uf2-split-right    # USB into the right half

   (or `qmk compile ...` and drag the .uf2 onto the RPI-RP2 drive).
3. Getting into the bootloader: hold the half's outer top key (P0, the B / J key) while plugging in its USB.
   From then on, NAV + SYM + the bottom inner left key (QK_BOOT) also works on the half that has the USB.
4. With a stick (module or gaming_left): plug the USB into the LEFT half (the stick is read by the half that talks to the computer).
   The typing build checks at power-up whether the module is plugged in (its DET pin is grounded).

## Latency settings
- `DEBOUNCE_TYPE = sym_eager_pk`: a press is reported on the first contact; the 5 ms window only filters chatter.
- `USB_POLLING_INTERVAL_MS 1`: 1000 Hz, the limit of the Pico's full-speed USB.
- Direct pins (no matrix scanning delay, no diodes), full-duplex PIO serial between halves.
- No tap-hold keys on letters: letters never wait for a timeout. The only buffered keys are W and V,
  which wait for the next key (a few ms while typing) because together they make Z.

## Layers
- BASE: Graphite (alt layout), Z = W+V combo. Thumbs: NAV, Space, Enter | SYM, Backspace, one-shot Shift
  (gaming build left thumbs: Space, Enter = stick click, NAV).
- NAV (hold left NAV): Esc, Tab, Caps Word, Del, Ins; one-shot GUI/Alt/Ctrl/Shift on the left home row;
  arrows, Home/End, PgUp/PgDn and media on the right; undo/cut/copy/paste/redo on the left bottom row.
- SYM (hold right SYM): all symbols, brackets mirrored (open on the left, close on the right).
- NUM (hold NAV + SYM): F1-F12 left, number pad right, GAME toggle, bootloader, STK_TOG (stick mode).
- GAME (GM_TOG on NUM): plain keys, no combos, no layers on the left half.
  With a stick: movement on the stick (WASD by default, analog gamepad after STK_TOG), number row and action keys
  on the fingers, Azeron-style. Typing build without the module: WASD on the fingers. Right outer thumb leaves GAME.

## Stick tuning (`keyboards/choc17/<build>/keymaps/default/keymap.c`)
`STICK_ROT_DEG`, `STICK_INVERT_X`, `STICK_INVERT_Y`, `STICK_ON` / `STICK_OFF` (WASD thresholds) and `STICK_RANGE`.
The centre is captured at power-up, so don't touch the stick while plugging in.

This firmware was written without a QMK toolchain at hand (checked with a C syntax pass against stub headers only).
If `qmk compile` complains, the message will point at the line.
