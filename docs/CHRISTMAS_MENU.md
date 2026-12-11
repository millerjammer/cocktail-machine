# Christmas menu (v2.1, updated for v25 hardware) - "Miller Mixology Christmas Bar"

Menu file: `software/config/recipes_christmas.yaml` · switch with **Admin → Menu → Christmas → Switch menu**, or set
`machine.menu_profile: christmas` in `config.yaml` (or `COCKTAIL_MENU=christmas`). The menu brings a subtle **festive
theme** (red/green, candy-stripe cards, slow falling snow - respects "reduce motion") on the guest pages and kiosk;
**Admin → Menu → Theme** = auto (follow menu) / on / off.

## Design rules this menu follows

* **8 still liquids on the pumps, everything fizzy topped by hand.** A peristaltic pump squeezes the tube, which knocks
  the CO₂ out of Prosecco/soda and foams the line. So sparkling wine, ginger beer and soda are **hand-poured toppers** at
  the pickup spot; the app tells the guest exactly what to add ("🫧 Topped by hand at pickup: 90 ml Prosecco"), on the
  drink card, the drink sheet and the "ready" screen.
* **No shaking, no muddling, no hot drinks.** Every drink is **built** (poured over ice) or **spin-mixed at station B**
  (v25: the servo drops a sprung arm so a 17HE08-driven wheel spins the puck back and forth - it reverses every ~1 s
  so the drink is agitated, not just swirled into a vortex). There is no ice station and no stir spoon any more:
  **ice goes into the glass by hand before it is placed on the free puck at S** (ice bucket + scoop at the load spot);
  the ice column below is the guide amount. The load-station scale tares on the iced glass, so weighed pours are exact.
  "Mulled" flavour comes from a cold **spiced mulling syrup** - the machine has no heater and a PETG/silicone path
  shouldn't see hot wine anyway. If you want hot mulled wine, warm a pot on the stove; it doesn't need a robot.
* **Garnish by hand.** Set up a little garnish tray next to the machine (list below); each drink's garnish note shows on
  the guest's phone when it's ready.
* **v2.2: the big pours are high-flow.** Pumps 1-4 and 8 (vodka, bourbon, red wine, pomegranate, cranberry) are Kamoer
  KPHM400s at ~5.5 ml/s, so 120 ml of wine takes ~22 s (v2.1: ~80 s at 1.5 ml/s). Pumps 5-7 (orange liqueur, lime, mulling
  syrup) stay standard ~1.5 ml/s pumps; their pours are small. Every drink is ready ≤90 s after ordering (`docs/LATENCY_V22.md`).

## The 8-bottle loadout

Chosen so switching from the Classic menu means swapping only **4 bottles** (pumps 2, 3, 4, 7) - vodka, orange liqueur,
lime and cranberry stay where they are. Admin → Menu shows the loadout with ✓/⚠️ against what's loaded; after swapping,
press **Apply loadout** (maps pumps and marks them full), then **Prime 6s** each swapped line.

| Pump | Bottle | Was (Classic) | Bottle size |
|---|---|---|---|
| 1 | Vodka | Vodka | 750 ml |
| 2 | **Bourbon** | Gin | 750 ml |
| 3 | **Dry red wine** (fruity, unoaked: Garnacha, Merlot, Zinfandel) | White rum | 1.5 L magnum, or 2 × 750 ml into a 1.5 L carafe |
| 4 | **Pomegranate juice** (100 %, e.g. POM) | Tequila | 48 oz (1.42 L) |
| 5 | Orange liqueur (Cointreau / triple sec) | Triple sec | 750 ml |
| 6 | Fresh lime juice (strained) | Lime juice | 1 L |
| 7 | **Spiced mulling syrup** (homemade, recipe below) | Simple syrup | 1 L |
| 8 | Cranberry juice cocktail | Cranberry juice | 1.5 L |
| by hand | **Prosecco** (or Cava/Champagne), **ginger beer**, **soda water**, Angostura bitters | | on ice at the pickup spot |

## The drinks (17, incl. 2 zero-proof)

ABV is before ice melt; pour time is the longest pump in the drink (pumps 1-4, 8 at ~5.5 ml/s, 5-7 at ~1.5 ml/s; pumps run in parallel). Ice is nugget ice, grams, **added by hand before loading**.
**v25:** the Method column below says **spin-mix N s at station B** (`method: mix`, `mix_s: N` in the YAML; old `stir`/`stir_s` keys still load).
With the pour-station (N) scale enabled, v25 pours **by weight, one pump at a time** (heaviest liquid first), so pour times
are the *sum* of the pumps rather than the longest one - a few seconds more per drink. With the N scale off it falls back to
the timed parallel pour above.

| | Drink | Base | One-liner | Recipe (ml) | Ice | Method | Hand finish |
|---|---|---|---|---|---|---|---|
| 🌺 | **Poinsettia** | sparkling wine | Cranberry and orange liqueur topped with chilled Prosecco - the Christmas-morning classic. | cranberry 45, orange liqueur 15 | 0 | build (flute) | **top 90 Prosecco**; 3 cranberries |
| 🥂 | **Mistletoe Royale** | sparkling wine | A Kir Royale with a festive twist: pomegranate and mulling spice under a cap of bubbles. | pomegranate 25, mulling syrup 10 | 0 | build (flute) | **top 100 Prosecco**; pomegranate arils + rosemary |
| 🍷 | **Frosty Mulled Wine** | red wine | All the cinnamon, clove and orange of mulled wine, served cold over nugget ice. | red wine 120, mulling syrup 20, orange liqueur 10 | 90 | spin-mix 8 s (wine glass) | orange wheel, cinnamon stick, star anise |
| 🎄 | **Christmas Sangria** | red wine | Red wine, pomegranate, cranberry and orange liqueur with a whisper of spice. | red wine 90, pomegranate 30, cranberry 30, orange liqueur 15, mulling 10 | 120 | spin-mix 6 s (wine glass) | orange slice, diced green apple, cinnamon stick |
| ⭐ | **Christmas Eve Sour** | bourbon + red wine | A New York Sour: spiced bourbon sour with a ribbon of red wine. | bourbon 50, lime 20, mulling 20, red wine 20 | 120 | build (rocks) | lemon twist (for the layered look, float the wine by hand over a spoon instead) |
| 🍸 | **Christmas Cosmo** | vodka | Vodka, orange liqueur, cranberry and lime, mixed ice-cold, on the rocks. | vodka 45, orange liqueur 15, cranberry 30, lime 15 | 120 | spin-mix 12 s (rocks) | sugared-cranberry pick, orange twist |
| 🦌 | **Rudolph's Mule** | vodka | Cranberry-red vodka mule finished with spicy ginger beer. | vodka 45, cranberry 45, lime 15 | 150 | build (copper mug / highball) | **top 90 ginger beer**; lime wheel + rosemary |
| 🪵 | **Yule Log Old Fashioned** | bourbon | Bourbon mixed long with mulling syrup - a fireside in a glass. | bourbon 60, mulling 10 | 120 | spin-mix 20 s (rocks) | 2 dashes Angostura, expressed orange peel |
| 🛷 | **Sleigh Ride** | bourbon | Bourbon with cranberry, pomegranate and lime - tart, bright and festive. | bourbon 45, cranberry 30, pomegranate 15, lime 15, mulling 10 | 120 | spin-mix 10 s (rocks) | rosemary sprig ("snowy pine") |
| 🎀 | **Red Ribbon Gimlet** | vodka | A vodka gimlet blushing with pomegranate and a little spice. | vodka 50, lime 20, pomegranate 20, mulling 10 | 120 | spin-mix 12 s (rocks) | lime wheel |
| 🔔 | **Jingle Juice Spritz** *(zero-proof)* | — | Cranberry, pomegranate, lime and spice topped with soda: all the sparkle, none of the booze. | cranberry 60, pomegranate 30, lime 15, mulling 15 | 120 | build (wine glass) | **top 60 soda**; rosemary + cranberries |
| ⛄ | **Reindeer Punch** *(zero-proof)* | — | A chilled, spiced pomegranate-cranberry punch for designated drivers and kids at heart. | pomegranate 60, cranberry 60, mulling 20, lime 10 | 100 | spin-mix 6 s (highball) | orange wheel, cinnamon stick |
| 🎅 | **St. Nick's Mule** | bourbon | A bourbon mule with mulling spice, finished with fiery ginger beer. | bourbon 45, lime 15, mulling 10 | 150 | build (copper mug / highball) | **top 90 ginger beer**; lime wheel + cinnamon stick |
| ❄️ | **Winter Wine Spritz** | red wine + sparkling | Red wine, cranberry and orange liqueur stretched with chilled Prosecco over ice. | red wine 60, cranberry 30, orange liqueur 15 | 90 | build (wine glass) | **top 90 Prosecco**; orange slice + rosemary |
| 🔥 | **Fireside Toddy** | bourbon | A cold toddy: bourbon, mulling spice and a squeeze of lime over nugget ice. | bourbon 50, mulling 25, lime 15 | 120 | spin-mix 10 s (rocks) | lemon twist, cinnamon stick |
| 🍾 | **Spiced Cranberry Mimosa** | sparkling wine | A holiday mimosa - spiced cranberry under a pour of chilled Prosecco. | cranberry 45, mulling 10 | 0 | build (flute) | **top 90 Prosecco**; sugared cranberries |
| 💜 | **Sugarplum Sour** | vodka | A spiced vodka sour blushed with cranberry - tart, silky and festive. | vodka 50, lime 20, mulling 15, cranberry 20 | 120 | spin-mix 12 s (rocks) | sugared-cranberry pick |

ABV / pour time (v2.2, from the running app; v2.1 in brackets): Poinsettia 10.6 % / 10 s (30) · Mistletoe Royale 8.1 % / 8 s (17) ·
Frosty Mulled Wine 13.5 % / 22 s (80) · Christmas Sangria 10.4 % / 16 s (60) · Christmas Eve Sour 22.9 % / 17 s (33) ·
Christmas Cosmo 22.9 % / 10 s (30) · Rudolph's Mule 9.2 % / 10 s (30) · Yule Log Old Fashioned 38.6 % (before dilution) / 11 s (40) ·
Sleigh Ride 17.6 % / 10 s (30) · Red Ribbon Gimlet 20.0 % / 13 s (33) · Jingle Juice Spritz 0 % / 12 s (40) · Reindeer Punch 0 % / 17 s (40) · St. Nick's Mule 12.7 % / 10 s · Winter Wine Spritz 12.3 % / 11 s · Fireside Toddy 25.0 % / 21 s · Spiced Cranberry Mimosa 6.8 % / 8 s · Sugarplum Sour 19.0 % / 13 s.

Wine-based: 7 (Poinsettia, Mistletoe Royale, Frosty Mulled Wine, Christmas Sangria, Christmas Eve Sour, Winter Wine Spritz, Spiced Cranberry Mimosa). Spirit-based: 8. Zero-proof: 2.

## Spiced mulling syrup (pump 7) - makes ~0.9 L, keeps 2 weeks in the fridge

* 600 ml water, 500 g sugar (or 400 g sugar + 100 g honey)
* zest of 2 oranges (peeler strips, no pith) + juice of 1 orange
* 6 cinnamon sticks, 12 cloves, 4 star anise, 6 cardamom pods (cracked), 20 g fresh ginger (sliced), ¼ nutmeg (grated)

Simmer 10 min, take off the heat, steep 1 h covered. **Strain through a fine sieve and then a paper coffee filter** -
spice grit will wear the pump tube and can clog the 3 mm line. Cool, bottle, refrigerate. Prime pump 7 and run a
20 s calibration (syrup is thicker than water: expect ~10–15 % lower ml/s than juice).

## Shopping list (≈60 drinks of the original 12, plus a few rounds of the 5 new drinks; ~30 ml per line for priming)

| Item | Need | Buy |
|---|---|---|
| Vodka | ~0.75 L | 1 × 750 ml (2 for a big crowd) |
| Bourbon | ~0.8 L | 2 × 750 ml |
| Dry red wine | ~1.2 L | 2 × 750 ml (or a 1.5 L magnum) |
| Prosecco (topper) | ~1 L | 2 × 750 ml, kept on ice |
| Orange liqueur (Cointreau/triple sec) | ~0.3 L | 1 × 750 ml (already on the classic loadout) |
| Pomegranate juice, 100 % | ~0.95 L | 1 × 48 oz |
| Cranberry juice cocktail | ~1.55 L | 2 × 64 oz |
| Limes | ~0.6 L juice | ~25 limes (or 1 L good bottled fresh lime) |
| Mulling syrup | ~0.65 L | make 1 batch (above) |
| Ginger beer (topper) | ~0.45 L | 4 × 12 oz cans |
| Soda water (topper) | ~0.3 L | 1 L bottle |
| Angostura bitters | a few dashes | 1 bottle |
| Nugget ice | ~6 kg + melt margin | ice maker running all day + a bag or two (see `ICE_OPTIONS.md`) |
| Garnish tray | | 2 oranges, 4 limes, 1 lemon, 1 bag fresh cranberries, 1 pomegranate, 1 bunch rosemary, cinnamon sticks, star anise, 1 green apple, sugar for the sugared-cranberry picks, cocktail picks |
| Glassware | | flutes (2 sparkling drinks), wine glasses (sangria, mulled, spritz), rocks, highballs/copper mugs |

**Load-spot setup (v25):** ice bucket + scoop next to station S; the kiosk shows how many of the 6 pucks are free and
whose turn it is. Only 6 drinks can be on the table at once - extra orders queue until someone collects a drink.

**Pickup-station setup:** Prosecco + ginger beer + soda in an ice bucket, a jigger, the garnish tray and a card
"Topped drinks: add the fizz shown on your phone". The app shows the topper and garnish on the ready screen.
