# Magnetic (Hall-effect) keyboard: verified design data

## Switch: Gateron Low-Profile Magnetic Jade / Jade Pro (Gateron model KS-33C)
- 3.5 +/- 0.2 mm total travel, actuation 0.1-3.3 mm, 0.01 mm rapid-trigger sensitivity (NuPhy spec). Sold in 70-packs.
- Mechanical footprint (GLPMJ_One "GATERON_KS-33C_ONLY", Partial-Gauss "HE_KB_switch", both agree):
  - NPTH 1.7 mm at (-5.08, 0) and (+5.08, 0)
  - NPTH 5.2 mm at the centre
  - no electrical pins
- Plate (Gateron KS-33 drawing, via Polymetis docs/datasheets):
  - 14.00 mm square cutout
  - 1.20 mm plate
  - plate top is 2.50 mm above the PCB top, so the gap under the plate is 1.30 mm
- Sensor position (GLPMJ_One): on the BACK copper, centred at (0, +4.3) in the footprint frame. GLPMJ draws a marker on the
  front silkscreen at the same spot. The switch has no keying feature, so the silkscreen must show which way it faces.
- Field at a sensor on the far side of the PCB: about 400 G (40 mT) at bottom-out (Partial-Gauss notes).
- Keycaps: KS-33 takes MX-stem low-profile caps; CFX MX (16.5 mm) is listed compatible (ergonautkb). Pitch stays 17 x 17 mm.

## Sensor: TI DRV5055A3QDBZR, SOT-23, LCSC C266128
- Ratiometric, bipolar, +/-88 mT range (A3), 6 mA each. GLPMJ_One uses this exact sensor with this switch.
- 34 sensors draw about 204 mA from 3.3 V.

## Controller (reference: peppapighs HE16, libhmk/keyboards/he16)
- AT32F405RCT7 (LQFP-64), 12 MHz crystal (X322512MSB4SI), high-speed USB, 8 kHz in libhmk
- Analog 3.3 V from a TLV75733 LDO; digital 3.3 V from an XC6206
- 2 x 74LV4051 multiplexers (select C13/C14/C15, inputs A0/A1) for 16 keys; MT9102ET sensors with 4.7 nF filters
- Protection and boot: USBLC6-2SC6, W25Q32 flash, BOOT button, polyfuse

## Architecture (user decisions)
- One controller in one half; the other half is passive (sensors + multiplexers), linked by shielded Cat6 (8 wires:
  3 select lines, analog outputs, 3V3, GND). One USB cable to the PC.
- libhmk sees one 34-key keyboard.

## Reference pinout (HE16, AT32F405RCT7 LQFP-64; pin 1 top-left, counter-clockwise: 1-16 left, 17-32 bottom, 33-48 right, 49-64 top)
- Power: 1 VBAT=+3V3, 36 +3V3, 64 +3V3, 63 GND, 31 GND, 12 VSSA=GND, 13 VDDA=+3V3A
- 2/3/4 = PC13/PC14/PC15 = MUX_SEL0/1/2
- 5/6 = HEXT_IN/HEXT_OUT (12 MHz crystal X322512MSB4SI, 2 x 30 pF)
- 7 = NRST; 60 = BOOT0 (10k pull-down + BOOT button to 3V3; factory AT32 DFU)
- 33 = OTGHS1_R (12k to GND), 34 = USB_D-, 35 = USB_D+ (HS PHY built in)
- 46 = SWDIO (PA13), 49 = SWCLK (PA14): test pads
- ADC-capable pins (libhmk at32f405 driver order): PA0-PA7, PB0, PB1, PC0-PC5. LQFP64 pins: PA0 14, PA1 15, PA2 16, PA3 17,
  PA4 20, PA5 21, PA6 22, PA7 23, PC0 8, PC1 9, PC2 10, PC3 11, PC4 24, PC5 25, PB0 26, PB1 27
- libhmk stores its settings in internal flash: the W25Q32 on HE16 is not needed.
- HE16 BOM (2-layer, GND pours both sides): 24x100n 0402, 16x4.7n 0402 (one per sensor output), 5x5.1k, 10k, 12k,
  10u, 3x1u, 2x2.2u, 2x30p, BSMD0805-050-24V polyfuse, TLV75733PDBV (+3.3VA), XC6206P332MR (+3.3V), USBLC6-2SC6,
  TYPE-C-31-M-12, 2x TS-1187A buttons (BOOT, RESET), 2x SN74LV4051A.

## Board plan (this design)
- 4 layers: F (nothing but switch holes + silk), In1 solid GND plane, In2 solid +3V3A plane, B = every SMD part + signals.
  Single-side (bottom) assembly at JLCPCB.
- Router: 0.125 mm grid, 0.15 mm track / 0.15 mm clearance (inside JLC's standard 4-layer capability), vias 0.6/0.3.
  Plane nets (GND, +3V3A) are not routed: every pad gets a short stub to its own via.
- Mux outputs on PA0-PA5 (3 local, 3 from the passive half over Cat6).

## Parts chosen (LCSC numbers verified)
- MCU: AT32F405RCT7-7, LQFP-64 7x7 mm, 0.4 mm pitch, C19674180 (the 10x10 RCT7 is not stocked). Same pin numbers as the
  10x10 part (datasheet Table 9 has one LQFP64 column): VDD 1/36/64, VSS 31/63, VSSA 12, VDDA 13, OTGHS1_R 33, D- 34, D+ 35.
- Sensors DRV5055A3QDBZR C266128; mux 74HC4051D,653 SOIC-16 C9386; LDO TLV75733PDBVR C485517; crystal X322512MSB4SI C9002
  (12 MHz, 20 pF load, basic part).
- Router for these boards: 0.1 mm grid, 0.12 mm tracks, 0.1 mm clearance (JLC 4-layer minimum is 0.09/0.09).
- USB-C TYPE-C-31-M-12 C165948; USBLC6-2SC6 C7519; XC6206P332MR-G C5446 (basic).
- RJ45 candidates (no magnetics, shielded, through-hole): kinghelm KH-RJ45-58-8P8C right angle C2683360; KH-5224-8P8C C2683357.
  Need the drawing before making the footprint.

## Progress log
- 2026-12-14: switch/plate/sensor/MCU/parts research done. Next: gen_he.py (layout, footprints, 4-layer router with
  plane nets, 0.1 mm grid), then Gerbers with inner planes, plates, libhmk keyboard.json.
- RJ45 link jack: Amphenol RJHSE-5381 (shielded, right angle, through-hole; LEDs unused), LCSC C599446, 5,722 in stock.
  Footprint: KiCad Connector_RJ.pretty/RJ45_Amphenol_RJHSE538X (copied to /tmp/ext/kicad-footprints).
  (RJHSE5380 without LEDs is C464586, same footprint family RJHSE5380.)
