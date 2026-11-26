# Ice options (v2.1): a ready-made nugget ice maker feeding the ice station

The v2 ice station (`mechanical/scad/ice.scad`) is a **doser**, not an ice maker: an insulated ~1.5 L hopper on a
load cell, a 2-start auger in a 50 mm barrel, and a chute into the glass at station B. Something has to make the ice.
For a Christmas party that's either bagged ice from the store or a **countertop nugget ice maker** next to the
machine. Nugget ice ("Sonic ice": small, soft, chewable pellets of compressed flake ice) is the best fit for this
machine: it flows through a small auger far better than cubes, never jams on a 50 mm barrel, chills a stirred drink fast,
and looks great in a wine glass or a mule.

Prices and specs below were checked on the linked pages on **Nov 22, 2026 (PST)**; prices move weekly.

## The shortlist

| | **GE Profile Opal 2.0 Ultra** (XPIO13SWSS) | **Silonn SLIM87T** | **EUHOMY nugget (handle)** | **Antarctic Star HZB-20DN** |
|---|---|---|---|---|
| Link | [GE Appliances](https://www.geappliances.com/appliance/GE-Profile-Opal-2-0-Ultra-Nugget-Ice-Maker-with-Side-Tank-XPIO13SWSS) · [Abt](https://www.abt.com/GE-Profile-Opal-2.0-Ultra-Nugget-Ice-Maker-with-Side-Tank-and-Scale-Inhibiting-Filter-in-Stainless-Steel-XPIO13SWSS/p/218075.html) | [Amazon B0GW326T7P](https://www.amazon.com/Silonn-Countertop-Chewable-Machine-Produce/dp/B0GW326T7P) | [Amazon B0GX9SKZHK](https://www.amazon.com/EUHOMY-Nugget-Maker-Countertop-Handle/dp/B0GX9SKZHK) | [Amazon B0GTZ9TRP3](https://www.amazon.com/Antarctic-Star-Countertop-Contactless-Self-Cleaning/dp/B0GTZ9TRP3) |
| Price (Nov 22 2026) | **$399** (sale; list $499) | **$127.47** (list $149.96) | **$189.99** | **~$280** (has ranged $240–$337) |
| Output / day | 38 lb (≈1.6 lb/h, ≈720 g/h) | 33 lb | 35 lb | 44 lb |
| Bin | 3 lb (≈1.4 kg), pull-out drawer | basket, capacity not stated by the listing | 1.8 lb basket | ~3.3 lb storage |
| Size (H × W × D) | 16.5 × 13.4 × 17.5 in, 37.7 lb | 12.9 × 11.3 × 8.9 in | 12.3 × 8.5 × 11.1 in | 17.3 × 10.6 × 16.3 in |
| How you get ice out | scoop from the drawer | scoop | scoop | **lever self-dispense** (contactless) |
| Water | side tank (fewer refills), scale-inhibiting filter | top-fill reservoir | reservoir, dual-pump self-clean | 2.4 L tank, self-clean |
| Noise | quiet (≈39–44 dB) | typical compressor | typical | noticeably loud in reviews |
| Hackable bits | Wi-Fi + SmartHQ app (status, schedules, Alexa); community Home Assistant integration → "bin full / add water" could feed the admin page | none (dumb) | none | the lever is a plain micro-switch: a servo could press it (not recommended - see below) |
| Notes | 3 in clearance at sides/back for the condenser air; 120 V, 2.5 A | 4.3★ from ~32k ratings, the budget pick | self-cleaning cycle is handy at a party | Bulky, loud; self-dispense spout is too low to reach our hopper |

Also seen: Frigidaire EFIC239AMZ ($169.99, 3 lb bin - lots of reliability complaints) and Deco Chef 46 lb
self-dispensing ($329.99). Neither beats the four above.

## Recommendation: **GE Profile Opal 2.0 Ultra** ($399)

* It's the one people keep for years; most of the cheap nugget machines are the same OEM unit with a 6–12 month life.
* **3 lb bin** = ~11 iced drinks banked before the party starts, and the drawer + scoop workflow matches our top-up port.
* Quiet enough to sit next to a bar where guests are talking.
* Wi-Fi/SmartHQ: you can schedule it to start making ice the morning of the party, and (optional) Home Assistant can
  tell you "add water" before it runs dry.

**Budget alternative:** Silonn SLIM87T at ~$127 - smaller bin, louder, but the ice is the same and it's a third of the price.
Buy two if you're expecting a crowd (two cheap machines out-produce one Opal).

### Throughput reality check (important for a party)

| | grams |
|---|---|
| Typical Christmas-menu drink | 90–150 g ice (avg ≈120 g) |
| Opal output | ≈720 g/h → **≈6 iced drinks per hour** at steady state |
| Opal bin, banked | ≈1.4 kg → ≈11 drinks |
| Our hopper (to the MAX line) | ≈750 g nugget → ≈6 drinks between top-ups |

So one ice maker cannot keep up with a busy bar on its own: the machine pours ~20–30 drinks/hour. Plan:
1. Run the maker all day; **bank ice** in a cooler (nugget ice keeps 6–8 h in a decent cooler, drained) - 3–4 bins = 4–5 kg.
2. Or buy **bagged nugget ice** (many Sonic Drive-Ins sell bags of their nugget ice - call ahead) and keep the maker for top-ups.
3. The wine/sparkling drinks on the Christmas menu (Poinsettia, Mistletoe Royale) use no ice at all, which helps.

## Integration with the machine

**Placement.** On the bench, **to the right of the electronics box**, rear edge in line with the frame, with the
3 in clearance GE asks for at the sides and back. Turn it so the condenser exhaust (side vents) blows **away** from the
hopper and the turntable, never into the frame. The drawer faces the operator so the scoop → hopper move is one step.

**How ice gets into the hopper - options considered:**

| Option | Verdict |
|---|---|
| **Manual top-up via a port in the lid + clip-in fill funnel** | **Chosen.** No mods to a mains appliance, no extra motors, one scoop (~300 g) every 2–3 drinks. The admin page already shows hopper grams and turns the bar red at `low_level_g`. |
| Gravity chute from the maker into the hopper | Rejected: the maker's ice exits ~4 in above the bench and our hopper inlet is at ~505 mm - you'd need the maker on a 20 in shelf above the machine; a chute touching the hopper would also **corrupt the load-cell reading** (the hopper is weighed). |
| Servo pressing the Antarctic Star's dispense lever | Rejected: its spout is too low, the machine is loud, and it means a servo poking a mains appliance. |
| Tube/auger conveyor from the bin | Rejected: nugget ice packs and melts in a long tube; a second food-contact auger isn't worth it for a party. |

**What changed in v2.1 mechanics** (`mechanical/scad/ice.scad`, STLs re-exported, clearance re-checked):

* **Lid top-up port** (32 × 40 mm, right-front quadrant) + **`ice_lid_plug.stl`** (insulated plug with a 5 mm foam pocket)
  + optional **`ice_fill_funnel.stl`** (clip-in funnel, 30 mm tall, mouth flared to the right/front so it clears the load
  cell, its bracket, the yoke and the frame). You no longer have to slide the lid out from under the load cell to refill.
  New clearance check `ice_fill_access`: the funnel **plus a vertical scoop column above it to z = 760 mm** hits nothing.
* **Funnel 60 → 75 mm tall**: hopper walls now 65° / 62° from horizontal. Nugget ice is soft and slightly sticky and
  bridges in shallow funnels; ≥60° keeps it flowing to the auger.
* **Melt drain 4 → 6 mm**: nugget ice sheds more water and small fines than cubes. Still drains via the 8 mm tube to the gutter.
* **Barrel stays 50 mm.** Nugget pellets are ~10–15 mm, so the 50 mm bore and 44 × 44 mm inlet are 3–4× the
  particle size - no change needed (cubes needed the big bore; nugget is easier).
* Capacity to the MAX line: ~1.5 L → **~750 g nugget** (bulk density ~0.45–0.5 g/ml) or ~1.1 kg of cubes.

**Software settings for nugget ice** (`software/config/config.yaml` → `ice:`; the comments list this preset):
`capacity_g: 750`, `rate_g_s: 12`, `jam_min_g: 3`, `overshoot_g: 5`. Then Admin → Ice station → **Calibrate** with a
known weight and **Test dispense 100 g** a few times into a glass on a kitchen scale.

**Keeping the hopper cold.** Wrap the hopper outside (not inside) in 6 mm closed-cell foam (already in the BOM), keep
the plug in, and top up little and often rather than filling it at the start - nugget ice in a printed hopper loses
roughly 10–15 % per hour at room temperature. Empty the hopper and run the auger in reverse for a second at the end of
the night; the drain takes the melt water.

**Food safety.** The hopper, barrel, auger, plug and funnel are food-contact PETG (4 walls, washed). Use the maker's
scoop, never hands. Descale/clean the maker per GE's manual before a party.

## BOM

Added as an **optional** line in `BOM.md` / `BOM.csv`: GE Profile Opal 2.0 Ultra, $399 (Silonn SLIM87T ~$127 noted as
the budget alternative). Two new printed parts (lid plug, fill funnel: ~30 g, ~1 h) are in `mechanical/PRINT_SETTINGS.md` (printed with Gutter A, plate 6 - not needed until the party).
