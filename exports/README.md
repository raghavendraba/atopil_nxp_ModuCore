# ModuCore N1 — exports usable without atopile

All files are generated from the design. Regenerate after any change with a
manufacturing build, then `"$(ato --python-path)" scripts/export_docs.py`.

## Fabrication and assembly (`../manufacturing/default/default.jlcpcb/`)

| File | What it is | Open with |
| --- | --- | --- |
| `default.gerber.zip` | Gerber X2: 6 copper layers, mask, paste, silk, fab, courtyard, outline, PTH/NPTH Excellon drills | KiCad GerbView, tracespace.io, JLCPCB/PCBWay upload |
| `default.odbpp.zip` | ODB++ of the whole board | Any fab's CAM, Altium/Allegro viewers |
| `default.bom.csv` | Bill of materials, JLCPCB format with LCSC numbers | Spreadsheet, JLCPCB assembly upload |
| `default.cpl.csv` | Pick-and-place (designator, X, Y, rotation, side) | Spreadsheet, JLCPCB assembly upload |
| `default.fabrication.html` | Fabrication drawing: stackup, drills, notes | Web browser |
| `default.manufacturing.html` | Manufacturing summary and CAM sign-off | Web browser |

## Netlist (`netlist/`)

| File | What it is | Open with |
| --- | --- | --- |
| `ModuCore-N1.net` | Protel/Tango netlist with real net names (126 parts, 193 nets) | KiCad (Pcbnew *Import netlist*), Altium, OrCAD, any netlist diff tool |
| `ModuCore-N1-netlist.csv` | One row per pin: net, designator, pad, pin name, value, part number, source address | Spreadsheet |

## Board images (`images/`)

| File | Shows |
| --- | --- |
| `ModuCore-N1-top.png` | Top copper and silkscreen with designators |
| `ModuCore-N1-bottom.png` | Bottom copper and silkscreen (viewed from the top) |
| `ModuCore-N1-copper-outer.png` | Top and bottom copper side by side |
| `ModuCore-N1-copper-inner.png` | Inner layers 1–4 |

## Schematic reference

`../docs/schematic-reference.html` lists every part and every IC pin connection,
grouped by circuit block. Open it in a web browser.

Per-footprint 3D models (STEP and GLB) are in
`../layouts/default/default.pcb.hl/assets/3d_models/`. A whole-board STEP
export is not available in this atopile version.
