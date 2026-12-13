# Weigh stations (load cells and HX711 hoods)

| STEP | Qty | Material | Est. each | Print notes |
|---|---|---|---|---|
| [`step/weigh_pad.step`](step/weigh_pad.step) | 2 | PETG | 23 g, 0.7 h each | One per weighed station (S and N). 6 if all stations are weighed. Cap face on the bed. M4×16 at the loaded end (not M4×20). |
| [`step/station_plug.step`](step/station_plug.step) | 4 | PETG | 23 g, 0.7 h each | One per un-weighed station. Lid face on the bed, hollow up. |
| [`step/cell_spacer_4mm.step`](step/cell_spacer_4mm.step) | 4 | PETG | 1 g, 0.1 h each | 2 per weighed station (one under each end of the cell). 8 more if all 6 stations are weighed. |
| [`step/cell_spacer_5mm.step`](step/cell_spacer_5mm.step) | - | PETG | 1 g, 0.1 h each | Same footprint as the 4 mm one; use instead of it if you want 1 mm more flex gap. |
| [`step/hx711_hood.step`](step/hx711_hood.step) | 6 | PETG | 7 g, 0.3 h each | Print 3 as modelled and 3 mirrored in the slicer. Rail face on the bed, pins and drip edge up. Board holes 2.54 mm on 15.24 mm centres. |

## How a weigh station works

A bar-type load cell (about 75 to 80 mm × 12.7 mm, M4 holes) is held between two 4 mm spacers. The fixed end bolts to the **lower disc** (M4×20 flat-head), the loaded end bolts to the **weigh pad** (M4×16 flat-head, **not** M4×20, which would nearly poke through the cell). The pad is a Ø94 cap that sits flush with the disc in a Ø97 bore, so the puck above it is weighed. A 45° cone under the pad stops it if someone leans on it (an overload stop). Un-weighed stations get a flush **station plug** instead.

The machine weighs at two stations (S for the cup check at load/pickup, N for weighed pours). The CAD supports up to 6.
**TODO (BOM):** the load-cell part number is not recorded consistently. The notes mention both 1 kg 75 × 12.7 mm cells (ASIN B09VYTQK9G) and a TAL220-style 5 kg 80 × 12.7 × 12.7 mm bar; measure yours before you print the pad.

The 1.5 mm overload-stop travel is probably more than the cell's rated deflection (typically 0.4 to 0.8 mm for this class); everyday cocktail loads are fine, but do not lean on the pad.

**HX711 hoods:** the six boards are 34.3 × 21.1 mm with two 2.54 mm holes 15.24 mm apart, 4.3 mm from one short end. The hoods bolt to the **outer faces of the 2020 side rails** with 2 × M5×12 button screws into T-nuts (12 + 12 for six), and hold the board on two printed pins (no board screws).
