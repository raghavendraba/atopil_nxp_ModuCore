# ModuCore N1

The first controller in the ModuCore modular platform: an NXP MCXN947
(dual Cortex-M33, VFBGA-184) on a 56 × 42 mm, 6-layer board, following the
FRDM-MCXN947 pin assignments. It has USB-C (5 V and high-speed USB), 10/100
Ethernet, CAN FD, microSD, QSPI flash, an LCD header, an RGB LED, buttons and
SWD debug.

Designed in [atopile](https://atopile.io). Everything below opens without it.

| What | Where |
| --- | --- |
| Gerber, ODB++, BOM, pick-and-place, fab drawing | [`manufacturing/default/default.jlcpcb/`](manufacturing/default/default.jlcpcb/) |
| Netlist (Protel `.net` and CSV) | [`exports/netlist/`](exports/netlist/) |
| Board images | [`exports/images/`](exports/images/) |
| Schematic reference (every part and pin, by block) | [`docs/schematic-reference.html`](docs/schematic-reference.html) |
| Guide to the exports | [`exports/README.md`](exports/README.md) |
| Design plan and decisions | [`plans/mcxn947-board.html`](plans/mcxn947-board.html) |
| Design source | [`src/`](src/) |

![Top side](exports/images/ModuCore-N1-top.png)

## Regenerate

```bash
ato build -b default            # in the atopile IDE: manufacturing build
"$(ato --python-path)" scripts/export_docs.py
```
