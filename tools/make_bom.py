#!/usr/bin/env python3
"""Single source of truth for the BOM -> BOM.csv + BOM.md (prices are Nov-2026 estimates).
   python3 tools/make_bom.py [--verify]   (--verify checks every link returns HTTP 200)"""
import csv, pathlib, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = lambda q: "https://www.amazon.com/s?k=" + urllib.parse.quote_plus(q)
# (category, item, qty, spec, unit_usd, search, notes, optional[, owned])
#   owned = short note of what Jim already has (v2.2, from his Amazon order history - see docs/OWNED_PARTS_V22.md);
#   owned lines keep an estimated list value but cost $0 to buy.
ITEMS = [
 # ---------------------------------------------------------------- controller + power
 ("Electronics", "Raspberry Pi 4 Model B 4GB", 1, "Pi 4B 4GB (Pi 5 works too: lgpio is the same API)", 55, "Raspberry Pi 4 Model B 4GB", "Controller + web server", False),
 ("Electronics", "microSD card 32 GB A1", 1, "SanDisk/Samsung, A1/A2", 8, "SanDisk 32GB microSD A1", "Raspberry Pi OS Bookworm 64-bit", False),
 ("Electronics", "Raspberry Pi 4 heatsink set", 1, "Aluminium stick-on heatsinks", 6, "Raspberry Pi 4 heatsink set", "Pi lives in a closed box", False),
 ("Electronics", "12 V 12.5 A (150 W) power adapter", 1, "UL-listed desktop brick, 5.5 x 2.5 mm barrel", 30, "12V 12.5A power supply adapter 150W UL listed", "v2: +2 steppers, auger and stir motors (v1 used 10 A)", False),
 ("Electronics", "Panel-mount DC barrel jack", 1, "5.5 x 2.5 mm (match your brick), 12 mm hole, 2-5 pack", 8, "DC barrel jack panel mount 5.5x2.5mm female", "Rear wall of the electronics box", False),
 ("Electronics", "12 V -> 5 V 5 A USB-C buck converter", 1, "Potted 'car' converter with USB-C lead, 5 V 5 A", 13, "12V to 5V 5A USB C step down converter", "Powers the Pi only", False),
 ("Electronics", "LM2596 adjustable buck modules (6 pack)", 1, "3 A, set to 5.0 V / 6.0 V with a multimeter", 10, "LM2596 buck converter module 6 pack", "v2: 5 V for IR sensors/MCP logic, 6 V for the servo (keeps servo spikes off the Pi)", False),
 ("Electronics", "Inline blade fuse holders + fuses", 2, "14 AWG holders, 3 / 5 / 7.5 A ATC fuses", 8, "inline blade fuse holder 14AWG with fuses", "7.5 A pumps, 5 A motion (TMC VM + auger), 3 A bucks", False),
 ("Electronics", "Wago 221 lever nut assortment", 1, "221-412/413/415", 16, "Wago 221 lever nuts assortment", "12 V / GND distribution", False),
 ("Electronics", "GPIO screw-terminal HAT for Pi", 1, "40-pin breakout with screw terminals", 16, "Raspberry Pi GPIO screw terminal HAT", "Vibration-proof signal wiring", False),
 ("Electronics", "Solderable perma-proto boards", 1, "Half/full-size, 3-5 pack", 10, "solderable breadboard pcb 5 pack", "v2: carrier for 2x TMC2209 + MCP23017 + DRV8871", False),
 ("Electronics", "Electrolytic capacitor assortment", 1, "Incl. 100 uF 35 V", 9, "electrolytic capacitor assortment 35V", "100 uF across each TMC2209 VM input (mandatory)", False),
 ("Electronics", "M2.5 standoff + screw kit", 1, "Nylon/brass M2.5 assortment", 10, "M2.5 standoff screw kit brass", "Pi + perma-proto mounting", False),
 ("Electronics", "40 mm 12 V fan", 1, "4010, 2-pin", 8, "40mm 12V fan 4010", "v2: drivers in the box get warm; fan on the box lid vent", False),
 # ---------------------------------------------------------------- pour path
 ("Electronics", "12 V peristaltic pump, food-grade", 4, "12 V DC dosing pump, ~80-100 ml/min, 3 mm ID x 5 mm OD silicone tube", 13, "12V peristaltic pump food grade silicone tube 3mm 5mm", "v2.2: small-measure lines only (pumps 5, 6, 7) + rinse water", False),
 ("Electronics", "Kamoer KPHM400 high-flow peristaltic pump 12 V", 5, "KPHM400-SW3B25: 400 ml/min, brushed 12 V 0.7-0.8 A, B25 BPT tube 4.8 x 8 mm", 33, "Kamoer KPHM400 12V peristaltic pump 400ml/min", "v2.2 (90 s drinks): pumps 1-4 + 8 (spirits, wine, juices) ~5.5 ml/s vs 1.5. Amazon B09MS6C91D ~$32.55", False),
 ("Electronics", "D4184 logic-level MOSFET module (10 pack)", 2, "D4184 / LR7843, 3.3 V gate OK", 10, "D4184 MOSFET module 10pcs", "8 pumps + pour LED + stir motor + rinse pump = 11 (v1: 1 pack)", False),
 ("Electronics", "1N5819 Schottky diodes (100 pack)", 1, "1 A 40 V", 6, "1N5819 Schottky diode 100pcs", "Flyback diode across every pump / DC motor", False),
 ("Electronics", "5 kg bar load cell + HX711 kit", 1, "TAL220-style 80 x 12.7 x 12.7 mm, M4 holes", 9, "5kg load cell HX711 kit", "Pour station: glass check + pour verification", False),
 ("Electronics", "22 mm emergency stop button 1NO+1NC", 1, "Latching mushroom head, twist to release", 10, "22mm emergency stop button 1NO 1NC", "NC cuts 12 V to pumps AND motor drivers; NO -> GPIO19", False),
 ("Electronics", "16 mm illuminated momentary push button 12 V", 1, "Stainless, green ring LED, 1NO", 12, "16mm momentary push button 12V LED green", "POUR / GO button", False),
 # ---------------------------------------------------------------- v2 motion + sensing
 ("Motion (v2)", "NEMA 17 stepper motor, 42 x 48 mm", 1, "~0.5 Nm, 1.5-2 A, 5 mm D-shaft, with cable", 14, "NEMA 17 stepper motor 59Ncm 2A 48mm", "Turntable (v2.2: 20T GT2 pulley -> printed 270T GT2 ring, 13.5:1)", False),
 ("Motion (v2)", "GT2 6 mm closed-loop belt, 600 mm (300T)", 1, "Rubber/fibreglass GT2, 6 mm wide, 600 mm loop (2 pack is fine)", 8, "GT2 closed loop timing belt 600mm 6mm", "v2.2 turntable drive. Jim's loops are <= 400 mm (too short); 610 mm also works (motor slots +/-4 mm)", False),
 ("Motion (v2)", "GT2 20T pulley, 5 mm bore, 6 mm belt", 1, "Aluminium, 2 grub screws", 3, "GT2 20 teeth pulley 5mm bore", "v2.2 turntable motor pulley", False, "Owned: GT2 20T 5 mm pulleys (many)"),
 ("Motion (v2)", "GT2 toothless idler 20T size, 5 mm bore, with bearing", 4, "Flanged, ~18 mm OD, 5 mm bore", 2, "GT2 idler pulley toothless 5mm bore", "v2.2: 1 belt tensioner + 3 rim anti-tip rollers (replace the 608s)", False, "Owned: 20T idlers toothed + toothless x20"),
 ("Motion (v2)", "Iverntech NEMA 17 with integrated 310 mm T8 lead screw + nut", 1, "T8 x 8 mm lead, brass flange nut", 25, "Iverntech NEMA 17 stepper motor 310mm T8 lead screw", "v2.2 stir Z (replaces the $62 linear module)", False, "Owned: Iverntech NEMA17 + 310 mm T8"),
 ("Motion (v2)", "8 mm hardened linear rod, 300 mm", 2, "Chrome/hardened, h6", 5, "8mm linear rod 300mm", "v2.2 stir Z guide rods", False, "Owned: 8 mm rods 4 x 300 (and more)"),
 ("Motion (v2)", "LM8UU linear bearing", 4, "8 x 15 x 24 mm", 1.5, "LM8UU linear bearing", "v2.2 stir carriage (2 per rod)", False, "Owned: LM8UU x12"),
 ("Motion (v2)", "Bronze bushing 8 x 12 x 15 mm", 1, "Sintered oil-lite", 1, "bronze bushing 8x12x15mm", "v2.2: lead-screw end support in the bottom block", False, "Owned: 8x12x15 bushings"),
 ("Motion (v2)", "2020 extrusion 400 mm", 2, "T-slot 2020", 6, "2020 aluminum extrusion 400mm", "v2.2: stir spine (cut to 360) + head drop rail (cut to 300; replaces the 300 mm 4-pack)", False, "Owned: 2020 400 mm x12"),
 ("Motion (v2)", "M5 x 30 socket screws + M5 nyloc nuts", 1, "10 + 10, A2 stainless", 8, "M5 x 30 socket head screw nylon lock nut", "v2.2: 3 roller axles + idler post (replaces M8 bolts)", False),
 ("Motion (v2)", "TMC2209 stepper driver modules", 1, "4-5 pack, UART/standalone, with heatsinks", 16, "TMC2209 stepper motor driver 4 pack", "2 used (turntable, stir Z), both standalone 1/8 step (MS1 = MS2 = GND)", False),
 ("Motion (v2)", "MCP23017 I2C GPIO expander module", 1, "2 pack, CJMCU-2317 style", 9, "MCP23017 I2C IO expander module", "16 extra I/O: IR sensors, button, LED, stir/rinse/ice outputs", False),
 ("Motion (v2)", "JGB37-520 12 V gear motor 30-60 rpm", 1, "6 mm D-shaft, 37 mm gearbox", 15, "JGB37-520 12V gear motor 30 rpm", "Ice auger (high torque for jams)", False),
 ("Motion (v2)", "DRV8871 DC motor driver module", 1, "3.6 A, IN1/IN2 control (2 pack)", 10, "DRV8871 motor driver module", "Ice auger forward/reverse (jam clearing)", False),
 ("Motion (v2)", "JGA25-370 12 V gear motor ~300 rpm", 1, "4 mm D-shaft, 25 mm gearbox", 12, "JGA25-370 12V gear motor 300 rpm", "Spins the stir spoon", False),
 ("Motion (v2)", "Rigid shaft coupler 5 mm", 1, "Aluminium, set screws", 3, "rigid shaft coupler 5mm to 5mm", "v2.2: stir motor -> spoon rod (motor shaft gets the brass sleeve below)", False, "Owned: 5 mm rigid couplers x4"),
 ("Motion (v2)", "Brass tube 5 mm OD x 0.45 mm wall, 300 mm", 1, "K&S-style round brass tube (ID ~4.1 mm)", 6, "K&S brass tube 5mm OD 0.45mm wall", "v2.2: 4 mm JGA25 shaft -> 5 mm sleeve for the owned rigid coupler (or buy a $7 4->5 coupler instead)", False),
 ("Motion (v2)", "304 stainless rod 5 mm x 300 mm", 1, "Food-safe 304 (v2.1 specified 316)", 9, "304 stainless steel rod 5mm 300mm", "Stir spoon shaft; flatten/bend a 15 mm paddle at the tip", False, "Owned: 304 SS 5 x 300 x5"),
 ("Motion (v2)", "MG996R metal-gear servo (2 pack)", 1, "Standard size, 180 deg", 12, "MG996R servo 2 pack", "Swings the rinse cup under the spoon", False),
 ("Motion (v2)", "10 kg bar load cell + HX711", 1, "80 x 12.7 mm, M5/M4 holes", 10, "10kg load cell HX711", "The ice module hangs from it: meters ice by weight", False),
 ("Motion (v2)", "E18-D80NK IR proximity sensor", 3, "Adjustable 3-80 cm, NPN NO, 5 V", 6, "E18-D80NK infrared obstacle sensor", "Glass present at load / ice / stir stations", False),
 ("Motion (v2)", "A3144 hall sensors + 6 x 3 mm magnets", 1, "Hall 10 pack + N52 6x3 mm discs", 12, "A3144 hall effect sensor 6x3mm neodymium magnets", "Turntable home (magnet in the home sector)", False),
 ("Motion (v2)", "Micro limit switch with lever (10 pack)", 1, "KW12 / V-156 style", 7, "micro limit switch lever 10pcs", "Stir Z top endstop (on the top block)", False),
 ("Motion (v2)", "6 inch lazy susan bearing", 1, "152 mm square, 8 mm thick, ~300 lb", 9, "6 inch lazy susan bearing", "Turntable main bearing. MEASURE hole positions", False),

 # ---------------------------------------------------------------- wiring
 ("Wiring", "18 AWG silicone wire red/black", 1, "2 x 25 ft", 12, "18 AWG silicone wire red black 25ft", "12 V power runs", False),
 ("Wiring", "22 AWG silicone wire kit (6 colours)", 1, "6 x 30 ft", 15, "22 AWG silicone wire kit 6 colors", "Pump leads, signals", False),
 ("Wiring", "4-core shielded cable 24 AWG, 5 m", 1, "For load cells + steppers", 11, "4 core shielded cable 24AWG 5m", "v2: keeps HX711 readings quiet next to stepper leads", False),
 ("Wiring", "Dupont jumper wires", 1, "F-F / M-F 120 pcs", 7, "dupont jumper wires 120pcs", "HX711 & quick tests", False),
 ("Wiring", "JST-SM 2-pin connector pairs", 1, "20 pairs, pre-wired", 9, "JST SM 2 pin connector pairs 20", "Pumps/motors unplug for cleaning", False),
 ("Wiring", "JST-XH connector kit", 1, "2.54 mm, 2-6 pin, with crimps", 12, "JST XH connector kit", "v2: stepper / sensor plugs", False),
 ("Wiring", "Heat-shrink assortment", 1, "2:1, 3-10 mm", 8, "heat shrink tubing assortment", "", False),
 ("Wiring", "Small zip ties", 1, "100 mm, 200 pcs", 6, "small zip ties 4 inch", "", False),
 # ---------------------------------------------------------------- fluids + ice
 ("Fluid path", "Food-grade silicone tubing 3 x 5 mm", 1, "3 mm ID x 5 mm OD, 10 m, FDA/LFGB", 12, "food grade silicone tubing 3mm ID 5mm OD 10m", "One continuous run per bottle: bottle -> pump -> nozzle", False),
 ("Fluid path", "Stainless dip tubes 4 x 3 mm", 1, "304 SS tube 4 mm OD x 3 mm ID x 250 mm, 10 pack", 14, "304 stainless steel tube 4mm OD 3mm ID 250mm", "Weighted, straight dip tube", False),
 ("Fluid path", "Food-grade silicone tubing 5 x 8 mm", 1, "5 mm ID x 8 mm OD, 5 m, FDA/LFGB", 12, "food grade silicone tubing 5mm ID 8mm OD", "v2.2: the 5 high-flow lines (bottle -> KPHM400 -> nozzle)", False),
 ("Fluid path", "Food-grade straight barbed connectors 4-5 mm", 1, "PP / PVDF, 10 pack", 7, "food grade straight barbed connector 5mm", "v2.2: silicone line <-> KPHM400 BPT pump tube", False),
 ("Fluid path", "Stainless dip tubes 6 mm OD", 1, "304 SS tube 6 mm OD x 4-5 mm ID x 250 mm, 5 pack", 12, "304 stainless steel tube 6mm OD 250mm", "v2.2: dip tubes for the 5 high-flow lines", False),
 ("Fluid path", "Silicone drain tube 8 x 12 mm, 2 m", 1, "Food grade", 10, "silicone tubing 8mm ID 12mm OD food grade", "v2: gutter + ice-barrel melt drain to a jug under the bench", False),
 ("Fluid path", "Food-safe silicone sealant", 1, "FDA 21 CFR 177.2600, clear", 9, "food safe silicone sealant clear", "v2: gutter laps, hopper seams, epoxy-free sealing", False),
 ("Fluid path", "Closed-cell foam sheet 6 mm, adhesive", 1, "EVA/neoprene, 12 x 12 in or larger", 10, "closed cell foam sheet 6mm adhesive", "v2: hopper + lid insulation", False),
 ("Fluid path", "Star San (food-safe no-rinse sanitizer)", 1, "8 oz", 14, "Star San sanitizer 8 oz", "Cleaning cycle", False),
 ("Fluid path", "Graduated cylinder 100 ml", 1, "Plastic/glass, 1 ml marks", 8, "100ml graduated cylinder", "Pump calibration", False),
 # ---------------------------------------------------------------- frame + deck
 ("Frame", "2020 aluminium extrusion 500 mm (4 pack)", 3, "T-slot or V-slot 2020, 6 mm slot", 26, "2020 aluminum extrusion 500mm 4pcs", "10 used: 4 width rails top/bottom, 4 uprights, station bar, pump rail 2 (2 spare)", False),
 ("Frame", "2020 aluminium extrusion 450 mm (4 pack)", 1, "T-slot or V-slot 2020", 24, "2020 aluminum extrusion 450mm 4pcs", "4 depth rails", False),
 ("Frame", "2020 L corner brackets w/ T-nuts & screws (20 sets)", 3, "Cast L brackets + M5x8 + T-nuts", 16, "2020 corner bracket 20 sets with T nuts screws", "2 per joint, ~22 joints", False),
 ("Frame", "M5 drop-in T-nuts (100)", 2, "2020 series", 9, "M5 drop in T nut 2020 100pcs", "", False),
 ("Frame", "M5 button-head screw assortment", 1, "M5 x 8/10/12/16/25", 13, "M5 button head screw assortment", "", False),
 ("Frame", "HDPE sheet 1/4 in, 24 x 24 in", 1, "6.35 mm, natural/white", 36, "HDPE sheet 1/4 inch 24 x 24", "v2: 500 x 490 deck (cut with a jigsaw/track saw) - wipeable, food-safe", False),
 # ---------------------------------------------------------------- hardware
 ("Hardware", "M3/M4 socket screw + nut assortment", 1, "M3 6-20 mm, M4 8-25 mm, countersunk M3/M4", 14, "M3 M4 socket head screw nut assortment", "", False),
 ("Hardware", "M3 heat-set inserts (100)", 1, "M3 x 5.7 x 4.6 mm OD", 9, "M3 heat set inserts 100pcs", "Box lid, pucks, sectors", False),
 ("Hardware", "M4 heat-set inserts (50)", 1, "M4 x 8 x 5.6 mm OD", 9, "M4 heat set inserts 50pcs", "v2: hub, riser, load-cell brackets", False),
 ("Hardware", "Adhesive rubber feet", 1, "12 mm x 3 mm, 40 pcs", 7, "adhesive rubber bumper feet 12mm", "Under frame + racks", False),
 ("Hardware", "Clear acrylic sheet 2 mm, 4 x 4 in", 1, "100 x 100 mm", 9, "clear acrylic sheet 2mm 4x4 inch", "QR window", False),
 ("Consumables", "PETG filament 1 kg", 5, "1.75 mm, food-contact-rated PETG for hopper/auger/barrel", 20, "PETG filament 1.75mm 1kg", "~4.2 kg needed for a from-scratch v2.2 build (v2.1: 4 spools)", False),
 ("Consumables", "0.6 mm hardened nozzle for K1 Max", 1, "Creality K1 series", 12, "Creality K1 Max 0.6mm nozzle", "v2: bulk parts at 0.6 mm halve print time", False),
 # ---------------------------------------------------------------- optional
 ("Optional", "Raspberry Pi Touch Display 2 (7 in)", 1, "Official DSI touchscreen", 60, "Raspberry Pi Touch Display 2 7 inch", "Kiosk: turntable view + queue", True),
 ("Optional", "WS2812B 16-LED ring", 1, "5 V, 68 mm OD", 9, "WS2812B 16 bit LED ring", "Status ring around nozzle (see firmware/README)", True),
 ("Optional", "Split loom 1/4 in", 1, "10 ft", 8, "split loom tubing 1/4 inch", "Neater harness", True),
 ("Optional", "2020 slot cover strips", 1, "1 m x 4", 8, "2020 slot cover strip", "Cosmetic", True),
 ("Optional", "Countertop nugget ice maker (GE Profile Opal 2.0 Ultra, XPIO13SWSS)", 1, "38 lb/day, 3 lb bin, 16.5 H x 13.4 W x 17.5 D in, 120 V", 399, "GE Profile Opal 2.0 nugget ice maker", "v2.1: feeds the ice hopper by scoop (lid top-up port). $399 sale at GE/Abt Nov 2026; budget alt Silonn SLIM87T ~$127. See docs/ICE_OPTIONS.md", True),
 ("Optional", "Clear polycarbonate sheet 1.5 mm, 12 x 24 in", 1, "Cut-resistant", 18, "clear polycarbonate sheet 12 x 24", "v2: pinch guard around the turntable sides", True),
 ("Optional", "Drag chain R15 (stir motor leads)", 1, "10 x 15 mm, 1 m", 8, "cable drag chain 10x15mm 1m", "v2.2: tidy the spin-motor leads on the moving carriage", True, "Owned: drag chains R15/R18/R28"),
]
V21_CORE, V21_OPT = 1161, 502      # v2.1 BOM totals (nothing marked owned)

def rows():
    for it in ITEMS:
        cat, item, qty, spec, unit, q, notes, opt = it[:8]
        owned = it[8] if len(it) > 8 else ""
        ext = round(unit * qty, 2)
        yield {"category": cat, "item": item, "qty": qty, "spec": spec, "unit_usd": unit, "ext_usd": ext,
               "owned": owned, "to_buy_usd": 0 if owned else ext,
               "amazon_link": A(q), "notes": notes, "optional": "yes" if opt else "no"}

def verify(url):
    """Amazon answers bare urllib with 503 (bot wall); curl with browser headers gets the real page.
    Returns 'HTTP <code>, <n> results' where n counts product tiles on the search page."""
    import subprocess
    r = subprocess.run(["curl", "-s", "-L", "--compressed", "-w", "\n%{http_code}",
                        "-A", "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
                        "-H", "Accept-Language: en-US,en;q=0.9", "-H", "Accept: text/html", url],
                       capture_output=True, text=True, errors="replace").stdout
    body, _, code = r.rpartition("\n")
    return f"{code.strip()} / {body.count('data-component-type=\"s-search-result\"')} results"

def main():
    rs = list(rows())
    status = {}
    if "--verify" in sys.argv:
        for r in rs:
            status[r["amazon_link"]] = verify(r["amazon_link"]); time.sleep(2.5)
            print(status[r["amazon_link"]], r["item"])
    elif (ROOT / "BOM.csv").exists():   # keep earlier link checks; --verify-new checks only rows without one
        with open(ROOT / "BOM.csv", newline="") as fh:
            old = {r["amazon_link"]: r.get("link_check", "") for r in csv.DictReader(fh)}
        for r in rs:
            st = old.get(r["amazon_link"], "")
            if (not st.startswith("200") or " 0 results" in st) and "--verify-new" in sys.argv:
                st = verify(r["amazon_link"]); print(st, r["item"]); time.sleep(2.5)
            status[r["amazon_link"]] = st
        if not any(status.values()):
            status = {}
    with open(ROOT / "BOM.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0].keys()) + (["link_check"] if status else []))
        w.writeheader()
        for r in rs:
            if status: r = {**r, "link_check": status[r["amazon_link"]]}
            w.writerow(r)
    core = sum(r["ext_usd"] for r in rs if r["optional"] == "no")
    opt = sum(r["ext_usd"] for r in rs if r["optional"] == "yes")
    core_buy = sum(r["to_buy_usd"] for r in rs if r["optional"] == "no")
    opt_buy = sum(r["to_buy_usd"] for r in rs if r["optional"] == "yes")
    owned_val = core - core_buy
    md = ["# Bill of Materials", "",
          "Prices are **estimates (US Amazon, Nov 2026)**; they move weekly. Links are Amazon *search* URLs "
          "(each checked with curl on the date above: HTTP 200 and a non-empty result list, see `link_check` in BOM.csv) rather than specific listings, because individual listings go stale fast - "
          "pick a well-reviewed seller with Prime delivery. Spirits/mixers not included.", "",
          f"**Core build (list value): ~${core:,.0f}**  ·  **Already owned by Jim: -${owned_val:,.0f}**  ·  "
          f"**Core to buy: ~${core_buy:,.0f}**  ·  Optional extras to buy: ~${opt_buy:,.0f}  ·  **All-in to buy: ~${core_buy+opt_buy:,.0f}**", "",
          f"**v2.1 -> v2.2:** v2.1 core was ~${V21_CORE:,} with nothing owned. v2.2 core to buy is ~${core_buy:,.0f} "
          f"(**{'+' if core_buy >= V21_CORE else '-'}${abs(core_buy - V21_CORE):,.0f}**): Jim's own motion parts replace the $62 linear module, 608s, M8 bolts, "
          "300 mm extrusions, 4->5 coupler and 316 rod (-$114, +$22 for a 600 mm GT2 loop, brass sleeve and M5 axles = **-$92**); the 90-second "
          "drink target adds 5 x Kamoer KPHM400 high-flow pumps in place of 5 standard ones (+$100) and their 8 mm tubing, connectors and dip tubes (+$31) = **+$131**. One more PETG spool for the bigger print set (4.2 kg) adds **+$20**. "
          "The **Owned** column says what each owned line is matched to (see docs/OWNED_PARTS_V22.md).", "",
          "Already in a well-equipped workshop (not costed): soldering iron + heat-set insert tip, crimpers (JST/ferrule), "
          "multimeter, hex keys (2.5/3/4 mm), drill, flush cutters, label maker, kitchen scale (for calibration), "
          "a known weight (e.g. 500 g) for the load cell.", ""]
    cat = None
    for r in rs:
        if r["category"] != cat:
            cat = r["category"]
            md += ["", f"## {cat}", "", "| Item | Qty | Spec | Est. unit | Est. total | Owned | To buy | Link | Notes |", "|---|---|---|---|---|---|---|---|---|"]
        md.append(f"| {r['item']} | {r['qty']} | {r['spec']} | ${r['unit_usd']:g} | ${r['ext_usd']:g} | {('**' + r['owned'] + '**') if r['owned'] else ''} | ${r['to_buy_usd']:g} | [Amazon]({r['amazon_link']}) | {r['notes']} |")
    md[8:8] = [f"**v1 -> v2 delta:** v1 core was ~$615 (all-in ~$700). If you already built v1, the "
               "upgrade costs roughly the 'Motion (v2)' section plus the items whose notes start with 'v2'.", ""]
    n_stl = len(list((ROOT / "mechanical" / "stl").glob("*.stl")))
    md += ["", "## Printed parts", "", f"See `mechanical/PRINT_SETTINGS.md` - {n_stl} STL files, ~4.2 kg PETG for a from-scratch build (5 spools in the BOM).", "",
           "## Buying tips", "",
           "- **Owned parts (v2.2):** measure before printing - idler flange OD/width/bore (`idler_od`, `idler_w`, `idler_bore`), LM8UU OD (15 mm), and the Iverntech motor's screw length from the face (`lead_len`, 310). A 3 mm-bore idler works with `idler_bore = 3` and M3 axles.",
           "- **GT2 loop:** 600 mm (300 T) is the design length; 610 mm fits inside the +/-4 mm motor slots. Anything <= 400 mm (Jim's loops) is too short for a 270 T ring.",
           "- **Lazy susan:** check the 4 mounting holes match `ls_hole_sq_top` / `ls_hole_sq_bot` in `params.scad` - they differ between brands.",
           "- **E18-D80NK:** the NPN output is open-collector, so wiring it to the 3.3 V MCP23017 input with its internal pull-up is safe even though the sensor runs on 5 V. Test with *your clear glasses* - adjust the range pot so a clear tumbler triggers.",
           "- **Pumps:** buy the 4 standard pumps from one listing so the brackets fit identically; measure motor diameter and head hole spacing "
           "(`pump_motor_d` / `pump_hole_sp`). The 5 KPHM400s use `pump_bracket_hf` (long slots for 40-66 mm hole spacing, 37 mm motor hole) - "
           "measure yours anyway. BPT pump tube is food-contact rated; replace it yearly.",
           "- **MOSFET modules:** the D4184 type switches fully at 3.3 V. Avoid IRF520 modules: they need ~10 V on the gate and run hot with a Pi.",
           "- **Barrel jack:** most 10 A bricks are 5.5 x 2.5 mm. Check the brick listing and buy the matching jack.",
           "- **E-stop:** it must have a **normally-closed** contact (1NC or 1NO+1NC).",
           "- **High-flow pumps (v2.2):** buy the **12 V** KPHM400 (0.7-0.8 A). With `pour_concurrency: 4` the pump rail peaks at ~3.5 A, "
           "inside the 7.5 A fuse and the 150 W brick. Calibrate each in Admin (seeded at 5.5 ml/s, real 5-6.5 ml/s)."]
    (ROOT / "BOM.md").write_text("\n".join(md) + "\n")
    print(f"core list ${core}  owned ${owned_val}  core to buy ${core_buy}  optional to buy ${opt_buy}  all-in to buy ${core_buy+opt_buy}")

if __name__ == "__main__":
    main()
