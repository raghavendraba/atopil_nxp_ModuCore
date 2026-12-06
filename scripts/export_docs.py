"""Generate tool-independent exports of the ModuCore N1 board.

Run from the project root after a manufacturing build:

    "$(ato --python-path)" scripts/export_docs.py

Writes:
  exports/netlist/ModuCore-N1.net          Protel netlist with net names, footprints, values
  exports/netlist/ModuCore-N1-netlist.csv  one row per pin: net, part, pad, pin name
  exports/images/*.png                     board renders (top, bottom, copper layers)
  docs/schematic-reference.html            per-block parts and pin connections
"""

from __future__ import annotations

import csv
import html
import re
from collections import defaultdict
from pathlib import Path

from fileformats.bindings.python import PCBBossClient

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "exports"
NAME = "ModuCore-N1"

BLOCKS = {
    "usb": "USB-C input and protection",
    "ldo": "Power: 5 V to 3.3 V",
    "mcu": "MCU: NXP MCXN947 core, clocks, debug, boot",
    "ethernet": "Ethernet: LAN8741A PHY and RJ45",
    "can": "CAN FD: TJA1057 transceiver",
    "sd": "microSD card",
    "flash": "QSPI flash",
    "rgb": "RGB LED",
    "lcd": "LCD header",
}
# Nets too large to list every member in a pin table.
BIG_NET = 12
PIN_TABLE_PREFIXES = ("U", "J", "H", "USBC", "Card", "X", "SW")


def first(props: dict, key: str, default: str = "") -> str:
    value = props.get(key)
    return value[0] if value else default


def pin_name_maps() -> dict[str, dict[str, str]]:
    """LCSC number -> {pad: pin name}, from the fetched part definitions."""
    maps: dict[str, dict[str, str]] = {}
    lead = re.compile(
        r"\.'?([^':\s]+)'?:\s*ELEC::Interfaces::Electrical\s*\{.*?"
        r'regex\s*&=\s*"\\A\(\?:([^)]*)\)\\Z".*?\.\s*~\s*([A-Za-z0-9_\[\]\.]+)\s*\}',
        re.S,
    )
    for path in (ROOT / ".ato" / "cache").rglob("*.ato"):
        text = path.read_text(errors="ignore")
        m = re.search(r'catalog_part_number\s*&=\s*"(C\d+)"', text)
        if not m:
            continue
        pads = maps.setdefault(m.group(1), {})
        for _, pad_regex, name in lead.findall(text):
            for pad in pad_regex.split("|"):
                pads.setdefault(pad, name)
    return maps


def fetch_components(client) -> list[dict]:
    items, offset = [], 0
    while True:
        r = client.inspect(
            "query",
            include=["components", "pads", "properties"],
            limit=40,
            offset=offset,
        )
        page = r["result"]["value"]["components"]
        items += page["items"]
        if not page.get("has_more"):
            return items
        offset = page["next_offset"]


def natural(s: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def render_images(client) -> list[str]:
    out = OUT / "images"
    out.mkdir(parents=True, exist_ok=True)
    views = {
        "top": dict(style="composite", layers=["front_conductor", "front_silkscreen"], labels="all"),
        "bottom": dict(style="composite", layers=["back_conductor", "back_silkscreen"], labels="none"),
        "copper-outer": dict(style="atlas", layers=["front_conductor", "back_conductor"], labels="none"),
        "copper-inner": dict(
            style="atlas",
            layers=["inner_1_conductor", "inner_2_conductor", "inner_3_conductor", "inner_4_conductor"],
            labels="none",
        ),
    }
    written = []
    for name, v in views.items():
        r = client.inspect(
            "view",
            style=v["style"],
            labels=v["labels"],
            color="layer",
            selection={"layers": v["layers"]},
        )
        for i, img in enumerate(r.get("images", [])):
            suffix = "" if i == 0 else f"-{i}"
            path = out / f"{NAME}-{name}{suffix}.png"
            path.write_bytes(img["data"])
            written.append(path.name)
    return written


def main() -> None:
    lead_names = pin_name_maps()
    with PCBBossClient.from_workspace(project=str(ROOT), target="default") as client:
        comps = fetch_components(client)
        images = render_images(client)

    parts = {}
    nets: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for c in comps:
        props = c.get("properties", {})
        ref = c["designator"]
        lcsc = first(props, "LCSC")
        names = lead_names.get(lcsc, {})
        pins = []
        for pad in c.get("pads", []):
            pad_name = pad["name"]
            for net in pad.get("nets") or []:
                nets[net].append((ref, pad_name))
                pins.append((pad_name, names.get(pad_name, ""), net))
        parts[ref] = dict(
            ref=ref,
            address=c["component"],
            block=c["component"].split(".")[0],
            value=first(props, "Value"),
            mpn=first(props, "Partnumber"),
            mfr=first(props, "Manufacturer"),
            lcsc=lcsc,
            package=first(props, "package").replace("Package_", ""),
            pins=sorted(set(pins), key=lambda p: natural(p[0])),
        )
    for net in nets:
        nets[net] = sorted(set(nets[net]), key=lambda rp: (natural(rp[0]), natural(rp[1])))

    # ---------------------------------------------------------------- netlist
    nl = OUT / "netlist"
    nl.mkdir(parents=True, exist_ok=True)
    with (nl / f"{NAME}.net").open("w") as f:
        for ref in sorted(parts, key=natural):
            p = parts[ref]
            f.write(f"[\n{ref}\n{p['package'] or p['mpn']}\n{p['value'] or p['mpn']}\n]\n")
        for net in sorted(nets, key=natural):
            f.write(f"(\n{net}\n")
            for ref, pad in nets[net]:
                f.write(f"{ref}-{pad}\n")
            f.write(")\n")
    with (nl / f"{NAME}-netlist.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["net", "designator", "pad", "pin_name", "value", "part_number", "source_address"])
        for net in sorted(nets, key=natural):
            for ref, pad in nets[net]:
                p = parts[ref]
                pin = next((n for pd, n, nt in p["pins"] if pd == pad and nt == net), "")
                w.writerow([net, ref, pad, pin, p["value"], p["mpn"], p["address"]])

    # ------------------------------------------------- schematic reference doc
    def others(net: str, ref: str, pad: str) -> str:
        members = [f"{r}.{pd}" for r, pd in nets[net] if (r, pd) != (ref, pad)]
        if len(members) > BIG_NET:
            return f"{len(members)} pins (power/ground net)"
        return ", ".join(members)

    e = html.escape
    rows = []
    by_block: dict[str, list[dict]] = defaultdict(list)
    for p in parts.values():
        by_block[p["block"]].append(p)
    order = list(BLOCKS) + sorted(b for b in by_block if b not in BLOCKS)
    toc = []
    for block in order:
        if block not in by_block:
            continue
        title = BLOCKS.get(block, block)
        toc.append(f'<li><a href="#{e(block)}">{e(title)}</a><small>{len(by_block[block])} parts</small></li>')
        rows.append(f'<section id="{e(block)}">\n  <h2>{e(title)}</h2>')
        rows.append("  <h3>Parts</h3>\n  <table data-rows=\"all\">\n    <thead><tr><th>Ref</th><th>Role (source)</th><th>Value</th><th>Part number</th><th>Maker</th><th>LCSC</th><th>Package</th></tr></thead>\n    <tbody>")
        for p in sorted(by_block[block], key=lambda p: natural(p["ref"])):
            role = p["address"].split(".", 1)[1] if "." in p["address"] else p["address"]
            rows.append(
                f"      <tr><td>{e(p['ref'])}</td><td><code>{e(role)}</code></td><td>{e(p['value'])}</td>"
                f"<td>{e(p['mpn'])}</td><td>{e(p['mfr'])}</td><td>{e(p['lcsc'])}</td><td>{e(p['package'])}</td></tr>"
            )
        rows.append("    </tbody>\n  </table>")
        for p in sorted(by_block[block], key=lambda p: natural(p["ref"])):
            if not p["ref"].startswith(PIN_TABLE_PREFIXES) or len(p["pins"]) < 3:
                continue
            rows.append(
                f"  <h3>{e(p['ref'])}: {e(p['mpn'])} pin connections</h3>\n  <table data-rows=\"20\">\n"
                "    <thead><tr><th>Pad</th><th>Pin name</th><th>Net</th><th>Connects to</th></tr></thead>\n    <tbody>"
            )
            for pad, name, net in p["pins"]:
                rows.append(
                    f"      <tr><td>{e(pad)}</td><td>{e(name)}</td><td>{e(net)}</td><td>{e(others(net, p['ref'], pad))}</td></tr>"
                )
            rows.append("    </tbody>\n  </table>")
        rows.append("</section>\n")

    doc = f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>ModuCore N1 schematic reference</title>
<meta name="ato:doc" content="1">
<meta name="ato:kind" content="report">
<meta name="ato:status" content="active">
<meta name="ato:fact" content="Board: ModuCore N1 rev A">
<meta name="ato:fact" content="Parts: {len(parts)}">
<meta name="ato:fact" content="Nets: {len(nets)}">

<p class="lead">Every part and every pin connection of the ModuCore N1, grouped by circuit block. Generated from the design by <code>scripts/export_docs.py</code>; readable without atopile.</p>

<aside><ato-block title="Blocks"><ul>
{chr(10).join(toc)}
</ul></ato-block></aside>

<section>
  <h2>How to read this</h2>
  <ul>
    <li><b>Role (source)</b> is the part's name in the design source (<code>src/*.ato</code>), which says what it does, e.g. <code>term_rxp.r</code> = RX+ termination resistor.</li>
    <li><b>Connects to</b> lists every other pin on the same net as <code>REF.pad</code>. Ground and supply nets are summarised.</li>
    <li>The full netlist is in <code>exports/netlist/</code> (Protel <code>.net</code> and CSV).</li>
  </ul>
</section>

{chr(10).join(rows)}
</html>
"""
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "schematic-reference.html").write_text(doc)
    print(f"parts={len(parts)} nets={len(nets)} images={images}")


if __name__ == "__main__":
    main()
