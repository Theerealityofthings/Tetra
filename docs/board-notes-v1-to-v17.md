# Thee Reality of Things, Tetra (`he_main/`, `he_remote/`): Kailh Star Magnetic Mini, 36 keys

Supersedes the Choc boards above **and** the first magnetic version (17 keys per half, Gateron). Order only these.

## v17 (this folder): flat back plates with a numbered mount puck
See `docs/Tetra_v17_back_plates_underside.png` and `docs/Tetra_v17_puck_left_underside.png`. Only the 3D prints change.
- **Stack** (z from the plate's underside): plate 0-4.0, PCB back at 8.0. Switch centre posts reach 5.9, pegs 6.7,
  the tallest chip near the mount (U12, left) 6.25, tie pins 5.0 if trimmed to 3 mm.
- **Puck** (`he_puck.py`): flange r 17.5 x 1.5 in a 1.6 deep recess (underside 0.1 above the plate's), body r 12.0 up
  to z 5.0. Centre hole 6.6; hex pocket 11.46 across flats from z 1.5 (1.4 mm floor), thin 1/4"-20 nut top at 5.57.
  12 pin holes 3.2 x 3.0 deep on r 9.0, 30 deg apart; hex corners sit between them (walls 1.3-1.5 mm).
  10 M2 countersunk holes on r 14.5 at 15 + 30k deg (k = 0..4) and opposite.
- **Plate** (`he_plate.py`, `PUCK = True`): opening r 12.2, ring r 12.2-16.6 up to z 5.0 with 10 pilot holes 1.7 mm on
  r 14.5 at 15 + 36i deg, index groove at 357 deg, four 8.6 mm foot recesses. Mount at (62.0, 18.64) left,
  (70.0, 18.64) right. The edge clip now uses real distances (smooth edge, 2 mm inside the board, 0.3 mm at screws).
- **Angles.** Puck hole k over plate hole k turns the puck 6(k-1) deg. `HAND` = 1 (left, clockwise seen from
  underneath) or -1 (right). Position n: mark n meets the groove.
- **Limits.** Mounting screw protrusion at most 6 mm (U12 on the left at 6.25, a peg of SW9 2.9 mm off the axis at
  6.7). No position on this board keeps both a peg and every part clear of the screw; this one keeps the full ring
  clear of the tie pins (17.9 mm away).
- **Checks.** Voxel fit of puck in plate at all five positions: 0 overlap, only the numbered pair open through.
  Meshes: every edge shared by exactly two triangles, no zero-size triangles. Nothing printed or measured.

## v16: right half's inner edge smoothed, labels turned the same way
See `docs/Tetra_v16_outline_and_labels.png`.
- **Edge.** On the right half the outline swelled out around the screw between the alt column and the link socket
  (a concave curve, a convex wrap around the screw's ring, then a straight run). It is now the straight run alone,
  still tangent to the 3.5 mm ring around the screw at (32.0, 14.0), carried up into one 16 mm arc that meets the alt
  column's edge at y = -5.24. Curvature never changes sign along it. Board added 0.26 cm2 (55.02 -> 55.28 cm2); the
  half's width and height are unchanged (102.8 x 75.4 mm) and it stays inside the mirrored left outline by 3.1 mm
  or more along the new stretch. The straight run also replaces 0.1 mm stair steps (at most 0.04 mm trimmed).
- **Label.** `Tetra` on the right switch plate is at 90 degrees like `THEE REALITY OF THINGS` on the left plate, at
  board (25.0, 35.5), its lower end level with the name's. The back-silk labels on the boards were already both at 0.
- **Unchanged.** Every footprint, track and via (item compare against v15); the left board and plate; parts lists
  and placement files; back plates (v15's files; the board edge only moved outwards); keycaps; firmware. The generator now carries the edge (`REM_EDGE_V16` in `he_board.py`) and reproduces the outline.
- **Checks.** Own checker 0 errors. KiCad DRC: right board 0 errors / 0 unconnected (13 warnings), right plate
  0 / 0 / 0, panel 0 / 0 (33, as v15). Gerbers against v15: `Edge_Cuts` differs only along the reshaped stretch
  (on the panel also its slot); inner planes gain 27 mm2 there and lose nothing wider than 0.08 mm; right plate top
  silkscreen is the turned label; panel top silkscreen is the frame text; outer copper, masks, paste, bottom
  silkscreen and drill files are identical. Panel geometry: 231.5 x 89.5 mm, 12 tabs where they were, slot
  1.98-2.02 mm, nearest copper to a tab 2.16 mm, 2.99 mm between the slots, rails 5.05 mm or more.

- **Found while checking, not changed.** The printed back plates' posts reach past the board edge at the screws
  that sit next to an edge: left 0.21-0.32 mm at three screws, right 0.19-0.41 mm at four (0.41 at the block screw).
  The plates are v13's shape, so v13-v15 have the same. The generator comment says the posts stay inside the edge;
  they do not quite. Cosmetic on a printed part; trimming them flush needs new back-plate files.

## v15: separate select lines for the two halves, split scan
- **What changed.** On the left board the link socket (and through the cable the right half's three muxes) is now
  switched by its own select lines, nets `SELL0-2` on controller pins 26 / 25 / 24 (PB0, PC5, PC4). The left half's
  three muxes keep `SEL0-2` on PC13-PC15. v14 and earlier drove all six muxes from one set of three lines.
- **Why.** With one set, every mux step is: switch, wait 4 us for all six lines, convert six readings (4.4 us). With
  two sets the driver switches a half's muxes the moment that half's three readings are converted, so they settle
  during the other half's conversions and only about 2 us of waiting is left. Model of the patched driver (0.74 us
  per conversion, 0.3 us per interrupt): 7.05 us per step instead of 9.05, a scan of about 42 us instead of 54,
  shortest settle before any sample 4.66 us (v14: 4.44). The smoothing filter's lag scales with the scan period, so
  at the same filter setting it drops in proportion.
- **How professionals do it (checked first).** The firmware author's own boards (HE60 v2) and a commercial board
  ported to libhmk (M256-WHE) run nine muxes from three shared select pins and wait libhmk's default 20 us per
  step: about 213 us per scan. Wooting's two HE uses a 16-channel analog mux and names USB power and LEDs as noise
  sources; it publishes no supply or timing figures. Open designs feed the sensors from a 3.3 V analog rail shared
  with the converter. Nobody found splits the select lines or runs the sensors at 5 V.
- **5 V sensors: looked at, not done.** TI gives 0.12 mT peak-to-peak noise at 5 V against 0.2 mT at 3.3 V. But the
  controller requires VDDA at the same potential as VDD, so the converter's reference cannot follow a 5 V sensor
  rail; the reading would no longer be ratiometric and would carry the 5 V rail's own noise and drift. USB cannot
  supply a regulated 5 V without a boost converter next to the analog section. And with about one count of
  converter noise the total would improve only about 15 %. A second-revision idea if the first board is noisy.
- **Routing.** Only the six select nets were ripped up and routed again, with the same spacing guard as v8
  (0.5 / 0.4 / 0.25 mm from analog copper before falling back). Five groups of spare pins, in several pin and routing orders, were tried;
  PB0 / PC5 / PC4 gave every connection at 0.4 mm or more. Analog within 0.5 mm of a switching line: 0 mm left
  (v14 1.4 mm). Select wiring 540 mm (v14 415 mm: three more nets), vias 300 (288). Sensor wiring 427 mm, unchanged;
  every non-select track and via is identical to v14.
- **Firmware.** `patches/0002-second-mux-select-group.patch` (on top of 0001) adds an optional second group of select
  pins to libhmk's AT32F405 driver and the split timing (`ADC_MUX_SPLIT_SCAN`), using the DMA half-transfer
  interrupt. `config.h` sets the pins and the mode; `keyboard.json` has `"delay": 2`. Fallback to v14's timing:
  remove the `ADC_MUX_SPLIT_SCAN` line and set `"delay": 4`. **A v15 board needs this patch**: stock libhmk drives one
  group only and would not scan the right half.
- **Checks.** Own checker 0 errors. KiCad DRC: left board 0 errors / 0 unconnected (20 warnings: v14's 19 plus one
  more unused socket-stub via), panel 0 / 0 (33). Gerbers against v14: mask, paste, silkscreen and outline identical
  (panel silkscreen: frame text only); outer copper differs on the six select nets only; planes differ around the
  12 new vias; drill 300 + 4 (left), 526 + 8 (panel). Patch: front-end compile with libhmk's warning flags, 0
  warnings in stock, scan-order, two-group and split modes; host-side model of ADC, DMA and timer running the real
  driver source stores all 36 keys from the right input in every mode. Not checked: a real build, a board.
- **Risk to know.** The left muxes switch while the first right-half reading is being sampled. Coupling should be
  small (no analog track within 0.5 mm of a select track), but it is new; if the first board shows it, use the
  fallback timing.

## v14: fourth pin moved off the screw
See `docs/Tetra_v14_screws_and_ties.png`.
- **Fourth tie pin.** In v13 it sat 5.3 mm from the top screw by the pinky. A screw with its spacer already clamps
  plate and PCB together there, and the model (which treats a screw as a single point) overrated a pin so close.
  Searching again with every spot nearer than 12 mm to a screw excluded found a better one in the same channel:
  left (28.4, 12.0), right (103.6, 12.0), 14 mm from the nearest screw, clear of tracks and 2.5 mm or more from
  parts on both boards. Worst key 0.082 left / 0.089 right (v13 0.104 / 0.097; with only three pins 0.128 / 0.110).
- **Sensor capacitors stay 4.7 nF, settle 4 us (as v13).** A first v14 draft used 2.2 nF and settle 3 us (scan 45 us
  instead of 51). Taken back: that estimate assumes the sensor's output holds still while the capacitor refills
  through 220 ohm. TI publishes no output impedance against frequency and the sensor's bandwidth is 20 kHz. If the
  output is slow the capacitor does not refill within the settle time, and what remains is the charge-sharing dip,
  Cmux / (CF + Cmux) of the step from the previous key scanned: with 40 pF on the mux output about 0.8 % of travel
  for 4.7 nF, 1.8 % for 2.2 nF, 3.9 % for 1 nF from a fully pressed neighbour (upper bounds). Test on the first
  board: swap the three capacitors of one mux group for 2.2 nF (C107043) or 1 nF, hold one key down and read the
  next key in scan order at settle 1-6 us. If nothing leaks, the smaller value and "delay": 3 are a parts-list change.
- **Checks worked through on paper (v14).** Gain: tolerances stacked leave 17 % headroom, typical switches would allow
  up to x1.9; gain is 2-4 % better signal-to-noise if the ADC adds no noise, 14-29 % at 1 count rms (x1.3 - x1.8);
  decide from the raw rest and bottomed readings of all 36 keys. Link cable: settles in 0.11 us at 1 m (100 pF
  assumed); the right half's ~55 mA drops at most 4.6 mV on a compliant cable's ground (about 6 counts, constant,
  removed by calibration); length does not matter electrically.
- **Not done, on purpose:** matching the USB pair (17.9 / 16.0 mm, 12 ps apart, inside the usual high-speed USB
  allowance) changes signal quality, not arrival time. Board traces are 0.6 ns end to end, the 1 m link cable 5 ns
  (a 0.3 m cable saves about 3.5 ns).
- **Actual-size page.** `Tetra_actual_size.html` now draws the v14 boards. Until this version it still showed the v10
  right half (block screw at its old spot and the old outline around it).
- **Checks.** Own checker 0 errors both. KiCad DRC: left board 0 / 0 (19 warnings), right board 0 / 0 (13), both
  plates 0 / 0 / 0, panel 0 / 0 (32). Gerbers against v13, object by object: exactly one pad moved on each board
  (the pin), nothing else on copper, paste, mask or outline; plate holes match board holes; panel = both boards,
  nothing missing. Parts lists identical to v13. Not checked on hardware: anything.

## v13: screws tested one by one, right screw moved to the alt column, metal standoffs
See `docs/Tetra_v13_screws_and_ties.png`. Figures are plate lift per newton of keycap pull (mm/N), worst key on a half.
- **Is any screw redundant?** With everything else in place, leaving out one screw gives: left block screw 0.37,
  left inner-bottom 0.65, under the pinky 0.43, top by the pinky 0.34, and the fifth one under the middle column
  0.14 (from 0.10). Right half the same pattern: 0.37, 0.67, 0.48, 0.34, 0.13. The four outer screws each carry a
  whole region; the fifth is the smallest contributor but still worth about a third, and it adds no board, so it
  stays. A hidden fifth pin could stand in for it on the worst key (0.110 / 0.101) but the average would be a fifth
  worse and everything would then hang on soldered pins. Going the other way, a fifth pin on top of five screws
  gains under 2 %: not added.
- **Are they in the best spots?** Each screw was moved 2 mm in eight directions with the outline and the plate model
  rebuilt each time (48 variants). Only spots that keep the head 1 mm from every keycap and the hole 2 mm from
  copper count. Nothing allowed was better by more than 0.005, with one exception: the right half's screw above the
  link socket. It serves the alt column's top key, so it moved from (27.5, 23.0) to (32.0, 14.0): that key goes
  from 0.167 to 0.09. Further up gains nothing more because the pinky column becomes the limit. The under-pinky
  screw would do better 2 mm further in, but its head would then touch a keycap.
- **Fourth tie pin** on both halves, between pinky and ring column (left (28.3, 2.5), right (103.7, 2.5)), clear of
  tracks on both boards: left worst key 0.128 -> 0.104.
- **Result:** worst key 0.104 left, 0.097 right (v12: 0.128 / 0.167), average 0.05 both. Pins left out: 0.32 / 0.29.
- **Metal standoffs.** The back plates no longer have printed posts for self-tapping screws. Each screw point is
  now: M2x5 from the top through plate, 1 mm spacer and PCB into a 4 mm threaded M2 standoff; the back plate is
  held by an M2x4 from underneath in a counterbore. Threads are metal, and plate + PCB stay assembled with the back
  plate off, which is what a tenting or arm-mount bottom needs. Gap under the PCB 4.0 mm (was 4.5; the tallest
  part is the 3.3 mm USB-C socket), so the keyboard is 0.5 mm thinner. Nearest copper to any hole centre is
  2.39 mm on either side, hence "at most 4 mm across" for standoffs and spacers. This does not change plate lift.
- **Cost of the move:** right board 55.02 cm2 (v12 54.44), box unchanged at 102.8 x 75.4; the bump's upper edge is
  now a longer straight slope from the screw down to the socket. Still inside the mirrored left outline as before.
- **Checks.** Own checker 0 errors both boards. KiCad DRC on the PC: left board 0 errors / 0 unconnected
  (19 warnings), right board 0 / 0 (13), both plates 0 / 0 / 0, panel 0 / 0 (32 = 19 + 13). Gerbers: boards differ
  from v11 only by the added 1.0 mm tie hole each and, on the right, the moved 2.2 mm hole; plate holes match board
  holes one for one (4 plated + 5 plain per half); panel = left + right shifted 101.5 mm, nothing missing, plus 60
  perforation holes, 4 tooling holes, 3 fiducials. Back plates are single solid pieces, 8.0 mm from underside to
  the top of the rest posts. Not checked on hardware: anything. The lift figures are model estimates.
- The panel notes under v12 below still apply (tabs, rails, ordering, price check done on the v12 panel, which was
  0.1 mm wider).

## v12: both boards in one panel, one order instead of two
See `docs/Tetra_v12_panel.png`. The boards are v11's, unchanged; only how they are ordered is new. The Totem ships as
one PCB that is broken into its two halves; v12 does the same for Tetra's two (different) boards.
- **What it is.** `tetra_panel/`: left and right board side by side in a 231.6 x 89.5 mm frame. A 2 mm routed slot runs
  round each board, interrupted by 6 tabs per half (5 mm wide, five 0.6 mm holes each). The frame has 5 mm rails, four
  2.0 mm tooling holes and three 1 mm fiducials, which is what JLCPCB asks for on a panel it assembles. One BOM
  (28 lines), one placement file (227 parts). In the panel file the right half's nets are named `R_...` and its parts
  `..._R`, so nothing clashes; left-half names are as before.
- **Where the tabs are.** Only where the edge is straight or nearly straight and nothing is close: every tab is 2.2 mm
  or more from any copper and 4.7 mm or more from any soldered part. Left: three on the top edge, two on the outer
  (pinky) edge, one at the end of the thumb row. Right: three on top, one on the outer edge, two along the bottom.
  The left half's bottom edge has parts 0.3 mm from it, so it carries no tab. The perforation holes sit just outside
  the outline (touching it), so breaking never bites into the board; what is left is a nub up to 0.3 mm high to file
  flush. No tab sits on a tight curve.
- **What it saves.** JLC's quote page on 17 Dec 2026 (bare boards, 5 pcs, 4 layers, 1.2 mm, ENIG, rest default): panel
  $73.34, separate boards $47.60 + $47.30 = $94.90. Fixed assembly fees from JLC's price list (Standard, one side):
  panel $83.60 (setup 25.56, stencil 7.86, 28 part types x 1.50, panel fee 8.18), two orders $126.84. About $65 less in
  total, before parts and shipping. The saving is per order, not per keyboard. JLC reviews customer panels by hand
  and can still add a charge; the separate-board files stay in `UPLOAD_TO_JLC/Alternative_separate_boards`.
- **What it costs.** Twelve nubs to file instead of the ones JLC's own rails would leave, and if one half ever needs
  a change, the panel is re-ordered as a whole (or that half alone from the separate files).
- **The plates stay separate.** A 2-layer plate order is about $8 before options; the panel fee alone is $16.54.
- **Checks.** KiCad DRC on the PC, whole panel: 0 errors, 0 unconnected, 32 warnings (the same 19 + 13 silkscreen and
  one-layer-via warnings as the two v11 boards, nothing new). Panel gerbers against the v11 gerbers, object by object:
  every pad, track, via, paste opening and silkscreen mark of both boards is present at the same place (right half
  shifted 101.6 mm), none missing; added are only the 3 fiducials, 60 perforation holes, 4 tooling holes and the frame
  text. Plated holes 520 = 291 + 229, identical. The cut layer is 13 closed loops (frame + 12 slot sections) and keeps
  every v11 outline segment except under the tabs. Inner planes: no difference wider than 0.08 mm anywhere; they end
  about 0.01 mm further from the edge, and at the tabs they stop 0.32 mm inside the outline so no copper is exposed
  when a tab is cut. Placement file = v11 left + v11 right shifted, row for row. Not checked: JLC's own review of the
  panel, which only happens when it is uploaded.

## v11: tie pins at mirror-image spots, right bump screw tested and kept
See `docs/Tetra_v11_screws_and_ties.png`. Only the left half changed from v10 (three tie holes moved in the PCB and
the plate, new left back plate); the right board, right plate and right back plate are v10's files unchanged.
- **Tie pins mirrored.** In v10 the left pins sat beside the top row and the right pins lower, where they clear the
  right board's capacitors, so the two plates did not match. I searched every hidden spot (under a keycap edge, 0.4 mm
  from switch bodies, 1.5 mm or more from any part on both boards, clear of the left board's tracks) for the best set
  that works at mirror-image positions. The best set is the right half's v10 positions; the left pins moved to match:
  left (45.5, 5.5), (62.7, 0.75), (79.9, 19.75), right the mirror images. On the left each is 4.1 mm from the nearest
  part and 0.9 mm or more from the nearest track; no track moved.

  | Lift per newton of pull, worst key | Left | Right |
  |---|---|---|
  | v10 | 0.125 mm/N | 0.167 mm/N |
  | v11 (mirrored) | 0.128 mm/N (pinky, middle row) | 0.167 mm/N (alt, top row) |
  | each half at its own best spots, not mirrored | 0.075 mm/N | 0.169 mm/N |

  The right half sets the worst case either way, so mirroring costs nothing overall.
- **Is the right half's screw above the link socket needed?** Tested by removing it in the model. Nothing pulls up at
  the screw itself; what it does is hold the inner side of the PCB, which the alt column hangs from once the plate is
  tied to the PCB. Without it the alt column's top key lifts 0.375 mm per newton (switches stay seated only to
  6.7 N); every other key stays under 0.2. Moving ties closer to that key (to within 1 mm of a capacitor) only gets it
  to 0.26-0.29. With the screw it is 0.167 (15 N). It stays. The other right-hand screw near it, above the last thumb
  key, is 21.6 mm away and holds the thumb row; it does not reach the alt column's top.
- **What the Totem does** (GEIGEIGEIST/TOTEM, checked against its repository): each half is a resin-printed top shell
  with the switch plate built in plus a bottom shell, joined by four standoffs per half that sit at the corners outside
  the key field, 12-16 mm from the nearest switch. Nothing is fastened between keys. Its PCB (1.6 mm, 2 layers) hangs
  in the top shell from the soldered or socketed Choc switches. Tenting is a second bottom shell with stick-on folding
  feet (13 or 20 degrees). What transfers: the tenting idea for a later back-plate variant, and the author's note that
  the first case was too tight (test-fit one switch in a plate before ordering). What does not: the shell's rim and
  corner standoffs make the case larger than the keys all round, and these magnetic switches have no pins to hang a
  PCB from.
- **Checks.** Own checker 0 errors. KiCad DRC on the PC: left board 0 errors / 0 unconnected (19 warnings, silkscreen
  overlaps as before), left plate 0 / 0 / 0. Left gerbers: 4 layers, 1.2 mm, 288 + 3 plated holes; the three tie holes
  are at the same coordinates in board and plate. Left back plate: one piece, 21.6 cm3, rest posts 1.3 mm or more
  clear of the tie pads. Parts lists, placement files, mapping and firmware unchanged.

## v10: no hook, five screws per half, plate tied to the PCB by hidden pins
Nothing is longer or wider than v8, and nothing new shows from the top. (Tie positions on the left changed in v11.)
- **Why.** v9's hook on the back plate worked on paper but added 2.4 mm at the top and showed as tabs above the keys.
  An extra top screw needed a visible peak in the outline. Resin or aluminium plates were ruled out (resin: 8x floppier
  than FR-4 flat, still 2x with ribs; aluminium: can stay bent, and a floating metal plate over the board). v10 does
  what Wooting and Epomaker do on their magnetic boards: the plate is fastened to the PCB inside the key field, from
  where the stiff PCB carries the pull. Their boards have room for screws between switches; this one has 0.2 mm
  between keycaps, so the ties sit under the plate, in the 3.2 mm channels between the switch bodies of two columns.
- **Tie pins.** Three per half: a plated 1.0 mm hole (1.8 mm pad, no net) in the PCB and the same hole in the switch
  plate. A pin soldered at both ends joins them with the 1.0 mm gap between. Left: between ring|middle, middle|index
  and index|alt, level with the top row. Right: same three channels, each at the spot furthest from any capacitor
  (2.4 mm or more from the nearest part; on the left 4.4 mm or more). Each hole's centre is 1.1 mm from the
  nearest switch top on both sides (pad edge 0.2 mm) and sits under the keycap edges. No track was moved for them on the left; the right board was re-routed
  anyway (below). The holes are harmless if left empty.
- **Screws.** Five per half, the same five spots mirrored except the fifth: left in the electronics block, right back
  in the link-socket bump (v8's spot). v9 had removed the right one because the hook made it redundant; without the
  hook it is what holds the alt column's side. The right outline is v8's again (54.44 cm2), still inside the mirrored
  left board everywhere except the left's block above the socket.
- **How much the plate lifts.** Lift at the pulled key per newton of pull (plate + PCB model, FR-4 1.2 mm both). Kailh's
  datasheet has no keycap pull-off force (only: the stem survives 30 N), so the force itself is unmeasured; 10 N is an
  assumption for a snug printed cap. Switches stay keyed to the PCB while the lift is under 2.5 mm (peg length).

  | | Left | Right | Switches stay seated up to |
  |---|---|---|---|
  | v10, pins soldered | 0.125 mm/N (pinky, middle row) | 0.167 mm/N (alt, top row) | 20 N / 15 N |
  | v10, holes left empty | 0.32 mm/N (index, top row) | 0.45 mm/N (index, top row) | 8 N / 5.5 N |
  | v9 with its hook | 0.106 mm/N | 0.094 mm/N | |
  | v8 | 0.43 mm/N | 0.61 mm/N | |

  Loads per newton of pull: 1.0 N or less on a tie pin, 1.5 N on a screw. The PCB itself now rises with the plate, up
  to 0.06 / 0.09 mm per newton, and bends most right at a tie: about 80-90 microstrain per newton in a model that
  overstates point loads, so roughly 800-900 at 10 N. The usual caution level for ceramic capacitors is about 1000,
  which is why every tie is kept 2.4 mm or more from any part. The plate itself is good for roughly 25-30 N by a rough
  stress estimate (11-15 MPa per newton in the strips between switch openings; FR-4 breaks at roughly 350-450 MPa).
- **Fallback that needs no board change.** If the pins are not wanted or not enough, two or three small hooks in the
  steps between columns can be added to the printed back plate alone (0.115 / 0.10 mm/N in the model). Not built.
- **Routing.** Left board: v9's routing unchanged, three pads added. Right board: re-routed for the bump screw and the
  ties with the same rules and clean-up passes as v9; the result matches v9's figures.

  | | v8 L / R | v10 L / R |
  |---|---|---|
  | Analog within 0.5 mm of a switching line (mm) | 1.4 / 3.7 | 1.4 / 2.9 |
  | ... of that, within 0.25 mm (mm) | 0 / 0 | 0 / 0 |
  | Sensor wiring (mm) | 466 / 473 | 427 / 438 |
  | Amplifier-input wiring (mm) | 31 / 19 | 31 / 19 |
  | Link + select wiring, right (mm) | 575 | 534 |
  | Vias | 270 / 212 | 288 / 226 |
  | Board area (cm2) | 60.44 / 54.44 | 60.44 / 54.44 |

  Parts lists and placement files are identical to v8 and v9. Mapping and firmware are unchanged from v7.
- **Checks.** Own checker 0 errors. KiCad DRC on the PC: left 0 errors / 0 unconnected (19 warnings), right 0 / 0
  (13 warnings), both plates 0 / 0 / 0; the warnings are the silkscreen overlaps as before. Gerbers: 4 layers, 1.2 mm,
  inner planes filled, 288 + 3 / 226 + 3 plated holes (vias + tie holes); plates: 5 screw holes + 3 plated tie holes
  each, same outline as their board. Back plates: one piece each, 21.6 / 21.8 cm3, no wall or lip; every rest post is
  1 mm or more clear of a tie pad. Screw heads 1.00 mm or more from every keycap, 2.3 mm or more of board around
  every screw hole.
- **Not proven.** The lift and strain figures come from a simple plate model. The soldered pin is the sure way to tie
  the plate; a tiny self-tapping screw from the back might also hold but is untried. Nothing since v3 has run on
  hardware. Measure a real keycap's pull-off force on a sample switch before deciding whether the pins are needed.

## v9 (superseded by v10): screws only where they hold something, back plate hooks the top edge
See `docs/Tetra_v9_screws_and_hook.png`.
- **Why.** The switches are not soldered (pegs in unplated holes, clipped into the switch plate), so pulling a keycap
  or a switch loads the switch plate, not the PCB. With v8's four screws a 10 N pull lifted the plate an estimated
  4.3 mm (left) / 6.1 mm (right) at the worst key; the right half's top inner corner (alt column) had nothing near it.
- **Screws.** Left 5, right 4, all M2, none of them makes the board bigger.
  - Kept: above the last thumb key, under the ring column, between the ring and pinky tops (both halves), and the
    left half's screw inside the electronics block (it does nothing for the plate, it holds the USB corner).
  - New on both halves: in the gap under the middle column, above the first thumb key (left (50.6, 36.3), right
    mirrored). Head to nearest keycap 3.2 mm, 2.4 mm or more of board around the hole, 3.6 mm clear of every part on
    the back, no change to the outline.
  - Removed: the right half's screw in the link-socket bump. It sat 21.6 mm from the thumb-side screw; with it the
    worst lift is 0.92 mm, without it 0.94 mm.
- **Hook instead of more screws.** The switch plate now reaches 0.8 mm past the PCB along the flat top of each column
  (four runs per half: 39 mm in total on the left, 32 mm on the right). The printed back plate has a 1.2 mm wall behind
  that edge and a 1.0 mm lip over it (0.25 mm play above the plate, 0.3 mm behind it). The lip stays 0.6 mm clear of
  every switch and keycap and is left open for 15 mm at the PC USB-C socket. With the back plate fitted the keyboard is
  2.4 mm taller at those four runs (75.4 -> 77.8 mm front to back); the width and both PCBs' sizes do not grow.
- **Estimated plate lift for a 10 N keycap pull** (plate-only model, FR-4 1.2 mm; treat the ratios as more reliable
  than the millimetres):

  | | v8 | v9 screws without the hook | v9 |
  |---|---|---|---|
  | Left, worst key | 4.3 mm | 3.2 mm | **1.06 mm** (pinky, middle row) |
  | Right, worst key | 6.1 mm | 14.1 mm | **0.94 mm** (alt, middle row) |
  | Mean over all keys, L / R | | 1.15 / 3.05 mm | 0.49 / 0.53 mm |

  The right half depends on the hook (14 mm without it): do not use the right PCB and plate without the back plate.
  Loads in that case: 15 N or less on any screw, 8.4 N or less on any hook run (1.2 N per mm of lip, about 5 MPa in the
  lip by my estimate, against roughly 48 MPa for MJF PA12). Typing loads go into the rest posts as before (a 5 N press
  moves the board 0.006 mm or less).
- **Right outline.** Around the link socket the right board is now the mirror image of the left's tab. Laid over the
  mirrored left board, the right board is inside it everywhere; the only difference is the left's block above the
  socket (6.7 cm2). Right board 53.79 cm2 (v8: 54.44), left 60.44 cm2 (unchanged); both 75.4 mm tall, 109.0 / 102.8 wide.
- **Routing.** Both boards re-routed around the new hole (and the new right outline) with v8's spacing rule, then two
  clean-up passes: sensor-to-resistor tracks that had been sent on a one-layer loop were replaced by a direct path
  with two vias where that saved 2 mm or more (9 nets per half), and on the right the amplifier feedback node FB0 was
  given first choice of path again (the first routing had it 5.4 mm longer than v8).

  | | v8 L / R | v9 L / R |
  |---|---|---|
  | Analog within 0.5 mm of a switching line (mm) | 1.4 / 3.7 | 1.4 / 2.9 |
  | ... of that, within 0.25 mm (mm) | 0 / 0 | 0 / 0 |
  | Sensor wiring (mm) | 466 / 473 | **427 / 438** |
  | Amplifier-input wiring (mm) | 31 / 19 | 31 / 19 |
  | Link + select wiring, right (mm) | 575 | **534** |
  | Vias | 270 / 212 | 288 / 226 |
  | Board area (cm2) | 60.44 / 54.44 | 60.44 / 53.79 |

  Cost: 18 / 14 more vias (two per shortened track). Parts lists and placement files are identical to v8. Mapping and
  firmware are unchanged from v7.
- **Checks.** Own checker 0 errors. KiCad DRC on the PC: left 0 errors / 0 unconnected (19 warnings), right 0 / 0
  (13 warnings), both plates 0 / 0 / 0; warnings are silkscreen overlaps as before. Gerbers: 4 layers, 1.2 mm, inner
  planes filled, 288 / 226 plated holes; plates 5 / 4 screw holes, outline 0.8 mm taller than the board's. Back plates:
  one piece each, 23.3 / 22.3 cm3; cross-sections checked at every hook run on both halves.
- **Not proven.** The hook is a printed fit that has not been tried: MJF parts vary by about 0.2-0.3 mm, so the lip may
  need a touch of sanding or may sit looser than drawn. The lift figures are estimates from a simple plate model.
  Nothing since v3 has run on hardware.
- **Spacers at the screws (new note, applies to earlier versions too).** Each screw head sits on the switch plate and
  there is a 1.0 mm gap between plate and PCB. Put a 1 mm M2 spacer or washer in that gap at every screw (9 in total),
  or tighten only until snug; otherwise tightening pulls the plate down against the switch clips next to the screw.

## v8: spacing rule in the router, smooth screw tabs, VDDA capacitor
- **Why v7's right board showed 14 mm of analog wiring within 0.5 mm of a switching line (v6: 8 mm).** It was not a
  trade made on purpose. The v7 remap needed a new routing; the router had no notion of keeping analog and switching
  nets apart, and the candidate was picked for the shortest sensor wiring only (476 mm, vs 484 in v6). The close runs
  were a side effect of that pick (4.3 mm of K_A0 and 3.2 mm of K_I1 beside SEL2). Estimated effect: a few hundredths
  of a pF against a 4.7 nF node, at most about 0.07 ADC count for about a microsecond after a select edge, before the
  reading is taken. Too small to measure, but it broke the "safe distance apart" rule, so v8 fixes the cause.
- **Router now has the rule.** Sensor, amplifier-input, mux-output and link analog nets keep 0.5 mm from select, USB,
  crystal, debug and sync tracks; a connection drops to 0.3 mm, then to the normal clearance, only where the spaced
  path would be more than 6 mm longer or does not exist. Candidates are ranked on spacing and length together.

  | | v6 L / R | v7 L / R | v8 L / R |
  |---|---|---|---|
  | Analog within 0.5 mm of a switching line (mm) | 17.9 / 7.7 | 16.6 / 13.7 | **1.4 / 3.7** |
  | ... of that, within 0.25 mm (mm) | 5.8 / 2.3 | 5.8 / 6.0 | **0 / 0** |
  | Sensor wiring (mm) | 462 / 484 | 466 / 476 | 466 / 473 |
  | Amplifier-input wiring (mm) | 31 / 25 | 31 / 20 | 31 / 19 |
  | Link + select wiring, right (mm) | 532 | 565 | 575 |
  | Vias | 260 / 205 | 261 / 211 | 270 / 212 |
  | Board area (cm2) | 60.21 / 54.21 | 60.21 / 54.21 | 60.44 / 54.44 |

  What is left near a switching line: left, 1.4 mm of the driven link line REM2 beside SEL1; right, 2.4 mm of REM1
  beside SEL0 and 1.3 mm of two sensor tracks where they leave a mux pin next to a select pin. Cost: 10 mm more
  link/select wiring on the right and 9 more vias on the left (new capacitor and its tracks included).
- **Screw tabs by the pinky column.** The two tabs (above the top pinky key, below the bottom ring key) were plain
  3.5 mm circles added to the outline, which gave a bump between two notches. Each tab now leaves the key edge beside
  it as one 10 mm arc that wraps the screw and runs into the existing inside curve: one S-shaped swoop, like the
  column steps. Board is only added (0.23 cm2 per half), none removed: the full 3.5 mm of material around each hole
  stays (ligament 2.53-2.56 mm, screw head support 100%, head to nearest keycap 1.00 mm or more, all as before).
  Both halves, both switch plates and the actual-size page follow. See `docs/Tetra_v7_vs_v8_outline.png`.
- **C18, 100 nF at the controller's analog supply pin (left board).** The AT32F405 datasheet's supply figure asks for
  100 nF + 1 uF on VDDA, placed as close to the chip as possible; v7 had the 1 uF only, 3.6 mm away through two vias.
  VDDA is also the ADC's reference on this package (no VREF+ pin), so this is the one supply pin every reading depends
  on. C18 sits directly under pins 13/12 with direct tracks to both. Same part as the other 100 nF (C1591): the parts
  list keeps 26 lines, the placement file gains one row. The first-flash pads (BOOT, +3V3) and the SWD/SYNC pads stay.
- **Mapping re-checked.** Straight-line sensor-to-mux distance: 286 mm left / 285 mm right with the current mapping;
  the best possible mapping for these chip positions is also 286 / 285 (the current one is the optimum); with the
  three muxes placed anywhere at all, ignoring keys, holes and pins, the bound is 279 / 283 (2.4% / 0.7%). Nothing
  further to gain from re-mapping or moving the muxes. Mapping and firmware are unchanged from v7.
- **Checks.** Own checker 0 errors; KiCad DRC on the PC: left 0 errors / 0 unconnected (19 warnings), right 0 / 0
  (14 warnings), both plates 0 / 0 / 0; warnings are silkscreen overlaps and one-layer vias as before. Gerbers: 4
  layers, 1.2 mm, inner planes filled, 270 / 212 plated holes. Parts lists and placement files match, all bottom side.
- **Still unproven.** Nothing since v3 has run on hardware. The next step that improves this design is a small first
  order and measurement (noise per key, hold-one-key crosstalk test, latency on the SYNC pad), not more layout work.

### v8 review: is every part needed, and is there a better architecture?
Every stage, what it is for, and what happens without it:
- Sensor DRV5055A4 + its 100 nF (the datasheet's bypass capacitor at each sensor).
- RK 220 R + CF 4.7 nF (C0G) per key: CF is the charge reservoir the mux node draws from when it switches to this key,
  so the line settles in about a microsecond; RK keeps that capacitance off the sensor's output stage. Without CF the
  scan delay would have to grow; without RK the sensor's output stage would drive that capacitor directly.
- 74HC4051 x3 per half + 100 nF each: 18 keys onto 3 analog lines. The alternatives are below.
- OPA365 x3 per half + 3 resistors + 100 nF each: x3.14 gain with offset (uses the ADC range the north-down magnet
  never reaches, +54% signal-to-noise vs v3) and a 30 ohm source for the ADC. Falls back to a plain buffer by
  changing resistors if a prototype ever showed a problem.
- 100 R in series on the right half's three outputs: isolates the amplifier from the cable's capacitance.
- USBLC6 clamps on the link lines, both ends: the link socket is an exposed connector wired to amplifier outputs and
  controller pins. Q1 + R5 keep the link socket's power pin off unless the right half is what is plugged in.
- Two regulators: sensors, muxes, amplifiers and VDDA on their own rail, the controller's digital supply on another.
- USB side: fuse, 2 x 5.1k (required for USB-C), clamp, 12 MHz crystal + 2 x 30 pF and the 12k reference resistor
  (required by the high-speed USB PHY), BOOT0 pull-down, reset capacitor (datasheet figure), bulk capacitors per
  regulator datasheet.
- Test pads (SWD, +3V3/BOOT, SYNC): no cost in routing or spacing; they are how the board gets flashed and measured.
Nothing found that the board is better off without. One thing was missing instead (C18).

Alternatives checked against published guidance:
- Sensors with an enable pin sharing a line (TI's own keyboard note, SLYA093, TMAG5253): removes the muxes, but each
  sensor needs 20 us typical / 45 us maximum to wake before it can be read, against about 1 us of mux settling here.
  Six steps would take 150-300 us instead of 51 us. Same noise class (0.17 vs 0.2 mT peak-to-peak). Worse for latency.
- One ADC pin per sensor, no muxes: needs 36 analog inputs and 18 analog wires in the link cable; this controller has
  one ADC, so the 36 conversions (27 us) stay sequential anyway. Only removes the settling delay.
- TI's rule for choosing sensitivity (the highest that does not saturate at full press) is what the A4 sensor + gain
  stage implements. TI's bench method (0.05 mm steps, sensor centred under the magnet) is the test to run on a prototype.
- Mux before the driver amplifier, RC with C0G at each mux input, amplifier settles within the sample window
  (Analog Devices' multiplexed data-acquisition articles): matches. ADC source resistance: datasheet allows 1.6 kohm
  at the sample time used; the board presents 30 ohm (left) and about 130 ohm (right).
- One unbroken ground plane, analog and digital kept apart by placement rather than by a split plane (Analog Devices,
  TI, Henry Ott): matches.

## v7: six-step scan
- Every mux has its six keys on inputs 1-6; inputs 0 and 7 are empty on all six muxes. On the right half the keys are
  now split 6/6/6 (key A1 moved from the middle mux to the alt/thumb mux); the left was already 6/6/6.
- What it buys the firmware: a scan of six positions instead of eight, 36 ADC conversions with none wasted, and the
  same ADC channel list at every step (no per-step reconfiguration). The six positions 1-3-2-6-4-5 form a loop in
  which only one select line changes per step, so each step makes one select edge instead of up to three.
  Scan time: about 51 us at `delay` 4 (stock 8-step scan on v6: 68 us), about 39 us at `delay` 2.
- Firmware: `keyboard.json` has the new key table; `config.h` sets `ADC_MUX_SCAN_ORDER {1, 3, 2, 6, 4, 5}`;
  `firmware/libhmk/patches/0001-optional-mux-scan-order.patch` (against libhmk commit 1d2b2e2, 32 lines in
  `src/hardware/at32f405xx/analog.c`) makes libhmk use it: `git apply` it in the libhmk folder before building.
  Without the patch, stock libhmk still works: it scans all eight positions and the two empty ones hold no keys.
  Both variants pass the compiler front-end check (0 errors, 0 warnings); neither has run on hardware yet.
- Why not fewer than six steps: steps = keys per analog line. Three or four steps would need 10-12 analog lines
  (4-6 more amplifiers, 5-6 analog wires in the link cable, twice the sensitive wiring into the controller) to save
  2-6 us of average latency; about 27 us of every scan is the controller's single ADC converting 36 readings, which
  fewer steps would not shorten.
- Boards: both re-routed, outlines unchanged. Sensor wiring 466 mm left / 476 mm right (v6: 462 / 484); analog wiring
  within 0.5 mm of a switching line 17 / 14 mm (v6: 18 / 8). KiCad check: 0 errors, 0 unconnected on both boards.
  Parts lists, placement files and switch plates are identical to v6; arm plates regenerated.

## v6: faster amplifiers, same boards
- The six x3.14 amplifiers are OPA365AIDBVR (LCSC C96626: 50 MHz, 25 V/us, zero-crossover rail-to-rail input, 30 ohm
  open-loop output impedance) instead of TLV9061 (10 MHz, 100 ohm). Same SOT-23-5 pinout and pads. Gain resistors are
  1k / 680R / 1.5k (C21190 / C23228 / C22843): the same ratios as 10k / 6.8k / 15k, ten times lower so the feedback
  node's stray capacitance stays far above the amplifier's 16 MHz closed-loop bandwidth.
- Why: the ADC converts the six mux outputs one after another, and its sample capacitor still holds the previous
  channel's voltage when it connects to the next pin. At gain 3.14 a TLV9061 has only 3.2 MHz of bandwidth to absorb
  that kick within libhmk's 0.28 us sample window. Simulated residue of a fully pressed neighbouring key in a reading
  (out of ~2100 counts of travel): v5 0.8 counts on the left and 2 on the right with the datasheet's output
  impedance, 4 and 12 if it is three times higher at these frequencies; v6 under 0.01 and under 0.7 over the same
  range. v6 keeps the fastest ADC setting; `config.h` still has the longer sample time as a commented-out fallback.
- The amplifier now settles a full-scale mux step in about 0.3 us, so it no longer limits how short `delay` can go; the
  remaining limit is each sensor's 4.7 nF reservoir recovering after the mux connects it (test on the first board).
- Zero-crossover input: the sensor signal (1.6-2.5 V on a 3.3 V supply) no longer passes through an input-stage
  hand-over region as it does in a TLV9061.
- Cost: about 33 mA more on +3V3A in total (16 mA of it over the link cable; sensors + amplifiers now ~110 mA, the
  regulator dissipates ~0.19 W), each amplifier 15 mW, about $0.5 per chip. libhmk already requests 500 mA from USB.
- Boards: routing, placement files and the right board's gerbers are identical to v5. The left board's bottom
  silkscreen adds a box around the two first-flash pads (TP4 +3V3, TP5 BOOT0) and the word BOOT with a leader line.
  KiCad check on the left board: 0 errors, 0 unconnected.
- Firmware check: all 20 libhmk source files pass a compiler front-end check (clang, Cortex-M4 target, libhmk's own
  strict warning flags, the exact settings libhmk's build script derives from `keyboard.json` + `config.h`): 0 errors,
  0 warnings. This checks syntax, types, the pin/mux tables and libhmk's size assertions; it is not a full build
  (no linking), so the first real PlatformIO build is still the final proof.

### v6 double-check of the sensitivity change (1.2 mm board + DRV5055A4 + x3.14)
- Range with every tolerance stacked, now including JLC's +/-10% board thickness (1.08-1.32 mm): amplifier output
  0.31-3.10 V (typical 0.61 V at rest, 2.32 V bottomed out). Nothing clips: the amplifier swings 0.02-3.28 V and the
  sensor itself peaks at 2.53 V against its 3.1 V linear limit.
- Noise: +54% signal-to-noise over v3 counting sensor noise and ADC step size only; about +95% if the ADC adds a
  typical 1 count of its own noise, because the amplifier lifts the signal above it.
- The one cost: the sensor's zero-field output may drift up to +/-1% of VCC over its whole temperature range, and the
  x3.14 stage amplifies that too. Spec-limit drift of a resting reading: 0.060% of travel per degC (v3: 0.044%).
- Heat: left half ~0.61 W (v3: 0.50 W), right ~0.18 W (v3: 0.12 W): about 5 degC and 1.7 degC above room once warm,
  under 1 degC more than v3. Worst-case warm-up drift of a resting key is then ~0.3% of travel (0.009 mm), far below
  any actuation point. The rejected DRV5056 option would have run the left half at ~1 W. Amplifiers sit 5.5-9 mm
  from the nearest sensor.
- If a future switch has its magnet the other way up or a different strength, the offset and gain are set by the
  three resistors per amplifier (R30-R38): a resistor swap, not a new board.

### Redundant work found in the scan
- (v6) 12 of the 48 ADC conversions per scan read mux positions with no key. Fixed in hardware in v7 (above).
- libhmk's main loop filters and processes all 36 keys on every pass, several times per scan on the same readings.
  Processing once per finished scan removes the repeats and makes the smoothing independent of loop speed (do this
  together with timing scans to the USB poll).

## v5: link sockets in mirror-image spots
- Both link USB-C sockets sit at the same place on the inner edge of each half (35 mm down, mirror images), so the cable
  between the halves runs straight across. Spot chosen by measuring every candidate on both halves: it is the highest
  the left socket can go without moving the controller and crystal, and it gave the least total board and the
  shortest link wiring of all the mirrored options (see docs/Tetra_v4_vs_v5.png).
- Left: socket 5 mm further in and up; the outline steps in below the controller block with a smooth inside corner.
  60.2 cm2 (v4: 61.5). Signal order unchanged: PC USB-C at the top -> controller -> link socket.
- Right: the top tab is gone; one smooth bump holds the socket, its four clamps, R5, C20 and the block screw
  (now just above the socket). 54.2 cm2 (v4: 54.3). Link + select wiring 532 mm (v4: 594).
- Sensor wiring 462 mm left / 484 mm right (v4: 464 / 478); analog wiring within 0.5 mm of a switching line 18 / 8 mm
  (v4: 22 / 9). KiCad check: 0 errors, 0 unconnected on all four boards. Same parts, BOM and firmware as v4.

## v4: amplified sensors on a 1.2 mm board
- Board 1.2 mm instead of 1.6 mm: the magnet sits 0.4 mm closer to its sensor. Kailh's figures: 120 -> 850 Gs over the
  stroke (1.6 mm board: 100 -> 600 Gs), 46% more field change.
- Sensors DRV5055A4 (+/-176 mT range, 7.5 mV/mT) instead of A3: even the strongest switch in tolerance (93 mT) stays
  linear to the bottom of the stroke.
- Each TLV9061 after a mux is a x3.14 amplifier with an offset: Vout = 3.14 Vin - 2.14 x 0.688 x 3.3 V (Rf 10k from
  output to IN-, 6.8k from IN- to +3V3A, 15k from IN- to GND; R30-R38). Kailh's drawing marks the magnet north pole
  down, so with the sensor under the board the reading only ever rises from mid-scale; the amplifier removes that
  unused half and stretches the rest over the ADC. Worst-case output stays 0.32-2.85 V. Settling at gain 3 is under
  1 us, inside the 4 us mux wait, so scan speed is unchanged. Offsets come from each stage's own divider on the
  ratiometric +3V3A rail, so the six channels cannot pull on each other.
- Net: about 54% better signal-to-noise than v3 with the same 2 mA per sensor (no extra heat or warm-up drift).
  The firmware uses that headroom for a lighter smoothing filter (config.h), so the filtered key position lags about
  half as long while noise stays below v3's.
- Sensor wiring: 464 mm left / 478 mm right (v3: 460 / 476), plus ~33 mm per half of amplifier-input wiring kept
  within 4 mm of each amplifier. Raw sensor wires near switching lines: 2 mm left (v3: 7), 9 mm right (v3: 6).
- KiCad check: 0 errors, 0 unconnected on both boards (silkscreen-trim and one-layer-via warnings only, as before).
- Firmware calibration start values: rest 1250, bottom-out threshold 1400 (expected rest 393-1109 counts, press swing
  at least 1738 counts). invert_adc stays false: north pole down + sensor under the board reads rising on press.

## v3: chips under the keys
- v3 over v2: the right half's three muxes are the smaller 74HC4051PW (TSSOP-16, LCSC C5645), so each sits closer to
  its keys: right-half sensor wiring **476 mm** (v2: 564), and its sensor lines now run as far from the select lines
  as v1.1's did (6 mm within 0.5 mm, none closer than 0.25 mm). The left half is unchanged from v2.
- The three muxes and their line drivers on each half now sit in open spots under the keys, each next to the keys it
  reads, instead of in the electronics block. Sensitive sensor wiring: **460 mm** on the left (v1.1: 942 mm) and
  **476 mm** on the right (v1.1: 966 mm).
- Left half: the block keeps the PC USB-C, power parts, controller, crystal and link socket and slides 9 mm toward the
  keys: **61.5 cm2** (v1.1: 66.4). Its block screw moved inside the block, just below the PC USB-C socket.
- Right half: only the USB-C link socket and its protection chips are left outside the keys, in a small tab:
  **54.3 cm2** (v1.1: 61.0). Its protection chips sit between the alt-column keys.
- Same parts and part numbers as v1.1 (100 nF capacitor = C1591). Firmware mux table regenerated for the new wiring.
- The two plates and arm plates are regenerated for the new outlines; on the left plate the brand name runs
  vertically up the narrower block.

## What it is
- 18 keys per half: 4 finger columns of 3, a 3-key alt column beside the index finger, 3 thumb keys. The thumb row hangs off
  the bottom of the index column at the same 0.2 mm cap gap; the controller block is a narrow vertical stack (USB, power, MCU, link socket) right against the alt column; the muxes sit under the keys.
- Switch: **Kailh Star Magnetic Mini, part CPG1353C01D01-03** (the one with 2300 Gs at full press; 2.8 mm travel).
  The board was designed from that part's drawing: 5.0 mm centre hole, 1.8 mm pegs at (+5,-5)/(-5,+5), magnet 4.5 mm
  below centre. Buy 5-10 first and check one against the plate before ordering boards.
- Keycaps: ring, middle, index and alt columns use **17 mm wide x 15 mm tall** caps on a 17.2 mm x 15.2 mm grid;
  the pinky column and thumb row use 15 x 15 mm caps on 15.2 mm. Every neighbouring cap is 0.2 mm apart.
  Kailh's drawing gives the 15.00 mm top housing the general +/-0.20 mm tolerance: across the 15.2 mm pinky/thumb
  spacing two worst-case switches just touch; between the 17.2 mm columns they have 2.2 mm to spare.
  Measure a few sample switches with calipers before ordering.
- Hot-swap by design: the switches have no pins (two plastic pegs and a centre post in unplated holes), clip into the
  switch plate and pull out with a switch puller. Nothing is soldered, and the contactless sensing adds no delay.
- Right half: its muxes sit under the keys; only the USB-C link socket sits in a small bump on the inner edge, 35 mm down (v5: the mirror image of the left's). Both link
  sockets face the inner edges, so the cable runs straight across between the halves.
- Five M2 screws per half (v10): above the last thumb key, under the ring column, between the pinky and ring tops, and
  in the gap under the middle column above the first thumb key (mirror-image spots on both halves), plus one beside
  the electronics (left: inside the block just below the PC USB-C socket; right: in the bump just above the link
  socket). No screw head lies under any keycap (at least 1.0 mm between every head and every cap, so a fully pressed
  key cannot reach one), and every head sits fully on the switch plate; at least 2.3 mm of PCB and of switch plate
  around every hole, 220+ N tear-out. Three hidden pins per half tie the switch plate to the PCB (v10 section above).
  The left half's USB-C corner has no screw right at it: unplug by the connector, not by yanking the cable sideways.
- Arm mount (3/8"-16 nut + ARRI pins) sits under the centre of all 18 key positions on each half, so typing loads
  spread evenly around it; every key has a rest post (the posts next to the mount sit just outside the nut pocket).
- Arm plate is shrink-wrapped: a smooth outline around the standoffs, rest posts and arm mount, no plate where nothing
  needs support (21.6 + 21.8 cm3). The controller area stays uncovered, so the
  test pads (flashing, SWD, SYNC) can be reached with the keyboard on its plate.
- Name: "THEE REALITY OF THINGS" on the left half, "Tetra" on the right, in back silkscreen, placed only on board that is already needed (and on each switch plate).
  Silkscreen is ink, not copper: it is placed after routing and has no effect on traces or noise.
- TP6 (SYNC, MCU pin 55 = PB3/SWO): a test pad for latency measurements. Firmware pulses it when a report is loaded,
  so a scope on TP6 plus a sensor output (any RK resistor) shows key-to-report time directly.
- Line drivers (v4: x3.14 amplifiers, see the v4 section): every multiplexer output goes through an op-amp before it reaches the ADC or the cable
  (one TLV9061 per mux on both halves, U20-U22; on the right half each also has a 100 ohm isolation resistor
  R20-R22 into the link cable). Without them the ADC's sample capacitor and the cable's ~100-200 pF share charge
  with the 4.7 nF sensor capacitors, leaving 1.5-3% of the previous key's voltage in each reading until it fades
  (~4 us per mux step). With them each step settles in about 1 us, the scan of all keys takes about 26 us, and the
  link cable is driven from a low impedance instead of being an antenna on a high-impedance node. The muxes sit where a
  wire-length search put them, under the keys: high-impedance sensor wiring is 460 mm on the left half and
  476 mm on the right (measured on the finished boards, sensor to mux plus mux to driver).
- Board outline: the electronics area is cut to the parts it carries (a 1 mm border around every part, the
  socket mouths on the edge and a full ring around the block's screw) instead of a rectangle (on the right half the edge is one continuous swoop: flattest across the link socket, fitted as tight as the parts and their wiring allow); no empty board is
  left around the name or above the electronics. The right half is 4.1 cm2 smaller. On the left the PC USB-C, power parts and controller sit 5.7 mm lower, so
  the left block's top is flush with the alt column too (1.7 cm2 less board, and slightly shorter wiring). All screws keep full head
  support.
- Right-half switches are turned a quarter turn (270 deg) on the board. The switch's two locating posts sit on
  opposite corners and a switch cannot be mirrored, so on the mirrored right half the posts used to land exactly
  where the muxes need to sit. Turned, the posts clear those spots and each Hall sensor (which sits under the
  off-centre magnet) faces the electronics. The keycap stem is a symmetric cross, so the same keycaps fit; just
  seat each right-half switch in its footprint as the silkscreen shows.
- Link protection: four USBLC6-2SC6 clamps (U30-U33) sit at the link socket on both halves, on every signal line (select
  lines, analog lines and CC). A static spark from plugging the cable in with USB connected goes into the clamps, not the
  MCU, muxes or line drivers. They add ~3 pF to lines that are actively driven, so settling time and noise are unchanged.
- Sensor output filter: each DRV5055 drives its 4.7 nF C0G capacitor through a 220 ohm resistor. TI's datasheet warns
  never to put a capacitor straight on the output (it can oscillate). The RC corner (~150 kHz) is far above the
  sensor's own 20 kHz bandwidth, so it adds no delay; the capacitor is the charge reservoir the mux/ADC sample from.
  Further noise filtering is done in firmware (oversampling), where it can be traded against latency.
- Columns: only the pinky column is splayed (8 deg, following the pinky's natural inward path when it curls); ring,
  middle, index and alt columns are straight. Stagger from average-hand proportions: ring and index 4.5 mm below the
  middle finger's home key, pinky 15.5 mm below, alt column 2 mm below the index. The controller block is straight.
- One USB cable to the PC: the left half has the controller (AT32F405, 8 kHz, libhmk); the right half is passive and
  sends its raw sensor voltages to the left half over a **full-featured USB-C to USB-C cable** (USB 3.x / 10 Gbps class,
  1 m or shorter), scanned in the same loop as the left keys. Nothing digital crosses the cable: its wires just carry
  the analog lines. A charge-only (USB 2.0) cable lacks the SuperSpeed wires and the right half will read nothing.
  Link socket J2 (Amphenol 12401610E4#2A) sits on the inner edge of each half; the left half's other USB-C (J1, top
  edge) goes to the PC.
  Wiring (works with either plug orientation at either end, no firmware help):
  - SEL0/SEL1 on the D+/D- wires, SEL2 on both SBU wires; the right half's three analog lines on the SuperSpeed pairs
    (REM0 on both TX "+" wires, REM1 on both TX "-", REM2 on both RX "+", RX "-" grounded), each driven by its op-amp.
  - Power: the left half's P-FET Q1 connects +3.3 V to the link's VBUS only when it sees the right half's 5.1 k on CC
    (R5). A PC or charger plugged into a link socket by mistake gets nothing; the right half plugged into a PC just
    runs from its 5 V (every part on it is rated for that).

## Ordering (JLCPCB)
| What | Files | Settings |
|---|---|---|
| Left PCB | `gerbers/he_main_gerbers.zip`, `he_main_bom.csv`, `he_main_cpl.csv` | 4 layers, **1.2 mm**, ENIG; assembly on **bottom side**; J2 (USB-C link) has 4 through-hole shell legs |
| Right PCB | `gerbers/he_remote_gerbers.zip`, `he_remote_bom.csv`, `he_remote_cpl.csv` | same |
| Switch plates | `gerbers/he_main_plate_gerbers.zip`, `gerbers/he_remote_plate_gerbers.zip` | 2 layers, **1.2 mm** FR4, no assembly (v10: three small plated holes each for the tie pins) |
| Arm plates | `he_main/he_main_arm_plate.stl`, `he_remote/he_remote_arm_plate.stl` | JLC3DP, MJF PA12 |
| Keycaps | `keycaps/keycap_17x15mm.stl` x 20 + `keycap_17x15mm_homing.stl` x 4 (ring/middle/index/alt), `keycaps/keycap_15.0mm.stl` x 12 (pinky + thumbs) | JLC3DP, MJF PA12 or resin |

- PCB at **1.2 mm** (v4). v3's note that 1.2 mm would flatten the last part of a press applied to the DRV5055A3; v4's
  DRV5055A4 plus x3.14 amplifier keeps even the strongest switch linear to bottom-out.
- In JLC's assembly preview, check the rotation of every bottom-side part (sensors, muxes, MCU) before paying.
- Parts not assembled by JLC: switches, keycaps, the USB-C link cable, M2 screws and spacers, the six tie pins.

## Assembly
1. Plate onto PCB (v10): put a 1 mm M2 spacer or washer on the PCB at each of the five screw holes, lay the bare
   switch plate on them and hold the two together (a few M2 screws and nuts, or clamps). Push a pin through each of
   the three tie holes (0.8 mm solid tinned copper wire, 20 AWG, or a 0.64 mm header pin), solder it on the plate's top
   and on the PCB's back, and trim it to about 1 mm on both sides. Keep the solder on the plate inside its 1.8 mm pad:
   the switch tops pass 0.2 mm from it.
2. Press the switches in from the top; the pegs drop into their holes. Nothing on a switch is soldered. Then screw the
   assembly to the back plate with the five M2 self-tapping screws (about 8 mm long: 3.4 mm of plate, gap and PCB,
   the rest in the printed post). The rest posts sit behind the keys (a few are left out over the arm nut pocket).
3. USB-C link cable between the two inner-edge sockets (J2); the PC cable goes into the left half's top-edge USB-C (J1).

## Firmware (libhmk)
- ADC sample time: libhmk's default (7.5 cycles = 0.28 us at the 27 MHz ADC clock) stays; v6's amplifiers are fast
  enough for it (see the v6 section). `config.h` keeps a commented-out 13.5-cycle line as a fallback (+11 us per scan).
- Scan speed: `keyboard.json` sets `"delay": 4` under `analog` (microseconds to wait after each mux switch). libhmk's
  default is 20 us, which makes a full 8-step scan ~200 us (~5 kHz): slower than the 8 kHz USB poll, so some polls would
  repeat old data. At 4 us a full scan takes ~75 us (~13 kHz), so every poll gets a fresh reading (Wooting calls this
  matching scan rate to polling rate). 4 us lets each key's 4.7 nF reservoir refill through its 220 ohm resistor after
  the mux connects it (~1 us time constant), leaving under half an ADC step of influence from the previous key. On the
  first board: if holding one key down shifts another key's resting reading, raise it to 6.
- Best noise/latency setting: scan continuously (each key about every 75 us) and use the ADC's oversampling with a light
  filter, then send the newest values at each 8 kHz USB frame. That roughly halves sensor noise for tens of microseconds.
- `firmware/libhmk/kailh36/keyboard.json`: copy into `libhmk/keyboards/`, build, flash over USB. There are no buttons: for the very first flash, bridge test pads
  TP5 (BOOT0) and TP4 (+3V3) with tweezers while plugging in USB; after that, update from the configurator.
  Where: back of the left half, the column of six round pads on the outer edge beside the controller, counted from the
  PC USB-C end: 1 SWDIO, 2 SWCLK, 3 GND, **4 +3V3, 5 BOOT0**, 6 SYNC. Bridge 4 and 5 only (3 is ground: do not touch
  3 and 4 together). The two pads are boxed on the silkscreen (v6). They sit 1 mm from the board edge and the arm plate
  does not reach them, so tweezers get in from the side with the plate on.
  No button is needed: the chip's built-in USB bootloader lives in ROM and cannot be erased, so the tweezer bridge
  always recovers the board, even from broken firmware. For day-to-day flashing, custom firmware should jump to that
  bootloader on a key combo held while plugging in (and on a configurator command). SWD pads TP1-TP3 take a debug probe.
- 36 keys: mux select C13/C14/C15; left muxes on A3-A5, right half (over the USB-C link) on A0-A2.
- Base layer is plain QWERTY + 3 thumbs per side; remap in the libhmk web configurator.
- Calibration start values: see the v4 section above (rest 1250, bottom-out threshold 1400).
- Key direction: Kailh's drawing marks the magnet north pole down, so keys read rising on press and `invert_adc` stays
  false. If a different switch batch reads backwards (pressed = released), the v4 amplifier cannot recover it: check
  the switch's magnet direction first.
- Resolution: libhmk stores travel in 255 steps, which over 2.8 mm is **0.011 mm per step**. Set actuation and rapid
  trigger in those steps. Real accuracy is set by sensor noise and calibration, not the step size. Custom firmware
  should keep travel in 0.001 mm units (16-bit) to get 0.01 mm settings.

## Streamlining review (USB-C version)
Every stage from magnet to PC was re-checked after the switch to USB-C:
- Sensor: DRV5055A3 (10 us delay, 20 kHz) stays. It is about a tenth of the budget; the unipolar DRV5056 would double
  the signal swing but only works if the switch magnet faces the right way, which can only be checked on a real switch.
- RC filter (220 ohm + 4.7 nF C0G): stays. It adds ~1 us, keeps the sensor stable and is the charge reservoir the mux
  samples from; a bigger capacitor would add delay without lowering the sensor's own noise.
- Line drivers: still needed on both halves (the cable's ~100-200 pF and the ADC sample capacitor would otherwise take
  1-4% of the previous key's voltage). TLV9061 (10 MHz, 6.5 V/us) settles a full-scale step in well under 1 us.
- Link: USB-C replaces the RJ45. Same speed (wires are wires), smaller plug, shielded pairs; the RJ45's tall body is
  gone, so the left block is 7.5 mm shorter, and the right block's top is flush with the alt column (its bottom stays above the thumb keys).
- Controller pins: the left muxes now enter the MCU on the side facing them and the link lines on the side facing the
  socket, so no analog line crosses another on the way in.
- What is left is firmware (below): continuous scanning, shortest ADC sample time, a short settle per mux step, and
  averaging chosen from measured noise.

## Latency budget (custom firmware)
| Stage | Time |
|---|---|
| DRV5055 response (TI: 10 us propagation delay) + RC filter | ~11 us |
| Wait for that key's next ADC sample (one 2 MSPS ADC; 48 mux slots incl. empty ones, 8 x (4 us settle + ~5 us converting)) | 0-~75 us |
| Wait for the next USB poll at 8 kHz | 0-125 us |
| **Total, key crossing the actuation point -> report on the wire** | **~110 us average, ~210 us worst** |
- USB 2.0 High-Speed through the USB-C port is the fastest link a keyboard can have: 125 us (8 kHz) is the shortest
  poll interval USB allows for HID, on USB 3 too. No 8 kHz keyboard can be under 125 us on *every* press; the poll wait
  alone is 0-125 us. The USB-C analog link adds about 5 ns (any cable would).
- How to get there: ADC sample time at its minimum (the op-amp drivers are low-impedance), ~4 us settle after
  each select change (the sensor's 4.7 nF reservoir refills through 220 ohm; measure on the first board), free-running ADC on a timer, DMA into RAM, scanning only the 36 used channels, no CPU in the loop;
  a timer re-zeroed on every USB SOF so the last scan of each frame finishes just before the report is loaded;
  the report built from the newest sample of each key; no debounce (Hall sensors don't bounce).
- Noise vs latency: each averaged sample costs ~22 us. Use per-key calibration (rest and bottom-out), a
  distance lookup table (field falls off with the cube of distance), rest-point drift tracking, and a rapid-trigger
  dead band of about 3x the measured noise. Measure noise per key at rest on the first boards before choosing averaging.
- Plug straight into a rear motherboard port (no hub, no front-panel cable).


## Noise spacing check
Across both boards, sensor and analog lines run within 0.5 mm of a switching line (select lines, crystal, reset, USB)
for 10 mm on the left and 6 mm on the right; closer than 0.25 mm for 1.6 mm on the left and none on the right. Raw sensor wires near a select line: about 7 mm on the left and 6 mm on the right;
only 2 mm (left half, a sensor's own output before its filter) is closer than 0.25 mm. These kicks repeat identically every scan, so calibration removes them. Every signal layer sits directly on a ground or power plane. The coupled kick from a select edge is under
0.001 mT, against the sensor's own 0.2 mT noise, and it settles before the ADC samples.
