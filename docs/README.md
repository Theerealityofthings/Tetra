# Tetra design notes

| Page | What it covers |
|---|---|
| [Board notes, versions 1 to 17](board-notes-v1-to-v17.md) | Every change with its reason and its checks: noise, screws, plate stiffness, sockets, order panel, latency budget. Long and technical |
| [Board notes, versions 18 to 22](board-notes-v18-to-v22.md) | Flash button, aluminum case, 17 × 15 mm keys, row stagger |
| [Where should the thumb keys go?](thumb-row-review.md) | What studies and keyboard designers say about thumb reach |
| [First research on magnetic switches](first-hall-effect-research.md) | Switch, sensor and controller choices from the start |
| [Order steps for the older version](order-steps-release-1.txt) | **Don't order from this.** Kept because the settings and part choices still help |

The notes were written while working, so they describe each version as if it were the current one. The newest version is on top.

## A few things we learned

- **Screws matter more than expected.** Magnetic switches aren't soldered, so pulling a keycap lifts the plate. Five screws per half kept the lift small in our model.

  ![Plate lift at each key](../images/plate-lift-v14.png)

- **Where wires run matters for noise.** Sensor lines are kept away from switching lines. After version 15, no sensor line runs within 0.5 mm of a switching line on the left board.
- **One panel is cheaper than two orders.** Both boards in one frame saved about $65 per order in our December 2026 price check.

  ![Both boards in one order panel](../images/order-panel.png)

- **Row stagger is harder to wire.** The row-stagger board leaves 4 straight lanes between keys, where the column-stagger board had 13.

  ![Wiring lanes on both boards](../images/routing-lanes.png)
