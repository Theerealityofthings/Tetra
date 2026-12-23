# Software

**None of this is finished.** There is a plan, a driver draft and a clickable mock-up.

## Tial, the settings app (mock-up)

Tial is the working name for the app that would set up Tetra. The pictures come from a mock-up. It talks to no keyboard, and its "Connected" label is only part of the picture.

| Keymap | Key depth and rapid trigger |
|---|---|
| ![Mock-up of the keymap page](images/tial-keymap.png) | ![Mock-up of the actuation page](images/tial-actuation.png) |
| **Adaptive keys and Magic** | **First start** |
| ![Mock-up of the rules page](images/tial-rules.png) | ![Mock-up of the first-run page](images/tial-first-run.png) |

The mock-up still shows the older 18-key plan. The pages' source is in [`tial-mockup/`](tial-mockup/), but they only run inside the design tool they were drawn in.

## Tetra's firmware (plan)

The keyboard's own program, planned from scratch so that every feature can be changed in the app. Our goal is about 90 microseconds on average from a key crossing its trigger point to the report on the USB cable. That is a calculation, not a measurement.

- [Full plan: scanning, features, storage, app protocol, updates, testing](firmware-and-app-plan.md)
- [Scan driver drafts](../firmware/README.md)

The letter layout we are making for Tetra will need some features this plan doesn't cover yet. We will add them once the layout is final.
