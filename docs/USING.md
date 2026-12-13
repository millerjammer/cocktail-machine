# Using the cocktail machine

For people who just want one (or who inherited one). If you are building it from scratch, start with [BUILDING.md](BUILDING.md).

Everything below was checked against the software in this repo (`software/`, FastAPI app plus static pages).
The machine's Raspberry Pi has the hostname `cocktails`, so on most home networks it answers at `http://cocktails.local` (the installer adds `avahi-daemon`). Use its IP address if that does not work.

| Who | Address | What |
|---|---|---|
| Guests (phones) | `http://<pi>:8000/` | The QR code points here: menu, order, live status |
| Host / admin | `http://<pi>:8001/` | Calibration, bottles, menu, queue, e-stop. Needs the admin PIN |
| Kiosk (an iPad on the bar) | `http://<pi>:8002/` | Full-screen display: menu, queue, the six pucks, order status and a QR code to the guest page. No controls |

The three ports are separate on purpose: the admin routes exist **only** on the admin port, so a guest on the guest port cannot reach them.

## 1. Setting up

1. **Power it up.** The Pi starts the app by itself (`cocktail.service`). Wait about a minute, then open the admin page.
2. **Admin PIN.** The PIN is `machine.admin_pin` in `software/config/config.yaml`. **The shipped value is `2468` and is marked "CHANGE ME"**; change it before a party. See [Changing settings that live in the config file](#changing-settings-that-live-in-the-config-file).
3. **Bar state after boot.** *Nothing moves on boot.* The bar starts **paused** (closed) and the turntable position is only **assumed** to be at stop 0 (Admin, Turntable shows "assumed (not homed)"). That is on purpose (`auto_home: false`): you will not see or hear anything when it boots.
   - Check that station 1 (the front, S) really is at the front. If it is not, press **⌂ Home (park arm, home table)** in Admin → Machine. The table finds the home switch and then moves to station 1.
   - When you are happy, press **Resume bar**. Guests can already order while the bar is paused; their orders wait.
   - After an **e-stop** or after the Octopus is unplugged or resets, the table is un-homed and **waits for you to press Home** again. It never re-homes by itself.
4. **Put the QR code where guests can see it.** Admin → Machine → **Print QR card** opens a printable card; `http://<pi>:8000/` is what it encodes. If guests cannot open it, see [QR code or "failed to fetch"](#qr-code-wrong-or-failed-to-fetch).
5. **Load the bottles** (next section), then calibrate (section 4).

### Changing settings that live in the config file

Most settings (pumps, calibration, bottle levels, menu edits, cup detection) are stored in the machine's database (`/var/lib/cocktail/cocktail.db`) and survive updates. A few come only from `config.yaml` (PIN, public URL, ports, guest limits, queue size, timeouts).

**The installer copies `software/` into `/opt/cocktail/` with `rsync --delete`, so editing `/opt/cocktail/software/config/config.yaml` is lost on the next update.** Either edit `~/cocktail-machine/software/config/config.yaml` in the repo and re-run the installer, or override with the environment variables the app reads (`COCKTAIL_ADMIN_PIN`, `COCKTAIL_PUBLIC_URL`, `COCKTAIL_GUEST_PORT`, `COCKTAIL_ADMIN_PORT`, `COCKTAIL_KIOSK_PORT`) in a systemd drop-in:

```bash
sudo systemctl edit cocktail
```
```ini
[Service]
Environment=COCKTAIL_ADMIN_PIN=your-new-pin
Environment=COCKTAIL_PUBLIC_URL=http://192.168.1.50:8000
```
```bash
sudo systemctl restart cocktail
```

## 2. Loading bottles, refilling, and the Full button

Admin → **Pumps** tab (*Bottles & pumps*). Each row is one pump (1 to 8):

* **Bottle** (the dropdown): which ingredient the pump is connected to. The recipes only use ingredients assigned to a pump.
* **Level**: a bar and `current / capacity` in ml. The capacity box is editable. The machine subtracts what it pours, warns when a bottle is below `low_level_warn_ml` (120 ml in the shipped config) and refuses a drink it cannot fill.
* **Full**: marks the bottle as full (level = capacity). Press it every time you put in a fresh bottle.
* **Prime**: runs the pump for 6 seconds to fill the line. Do this after connecting a new bottle or tube.
* **Run**: runs the pump for the number of seconds in the box at the top of the table (to test it).

**Level can only be set to an arbitrary number through the API**, not the web page (the page offers Full and capacity only). For example, to say pump 3 has 400 ml left:

```bash
curl -X PATCH http://cocktails.local:8001/api/admin/pumps/3 \
  -H "X-Admin-Pin: <your pin>" -H "Content-Type: application/json" -d '{"level_ml": 400}'
```

**Swapping to a different menu's bottles:** Admin → **Menu** shows the bottle each pump should hold for the selected menu ("Now loaded" versus "Bottle for this menu"). After you physically swap bottles press **Apply loadout**: it assigns the ingredients and sets those pumps to full.

**Reset all pumps to the config file's seed values:** `POST /api/admin/pumps/reset` (this overwrites your calibration, so it is not a button).

**Cleaning:** Admin → **Cleaning**: warm water 30 s, food-safe sanitizer 30 s and wait 2 min, fresh water 30 s, then tubes in air 15 s. The page has a "Run all pumps" button with a seconds box.

## 3. Guest ordering

1. A guest scans the QR code and opens the menu. They give a name (kept in their phone) and tap a drink. Drinks that can have ice offer an ice option; choosing ice reduces the poured volume (`ice_volume_reduction_pct`, 30 % in the shipped config, editable in Admin → Recipes) and the load prompt then asks for the cup "with ice".
2. The order joins the queue. The guest sees their position, an ETA and live progress.
3. When it is their turn the page says **"Place your cup at the load station"**. They put the cup in the puck at the front and the machine notices it on the load-station scale. If the scale does not notice, the guest can tap **Go**, or the host can press the POUR button (`glass_detect: auto` accepts all three).
4. The table moves the cup to the pour station, the pumps fill it by weight, an optional spin-mix follows, and the cup returns to the front. The guest's phone says it is ready; they pick up the cup.

### Out-of-order serving ("I'm here")

A guest who wandered off must not stall the line.

* A guest counts as **ready** after tapping **Go**, tapping the **"✋ I'm here — serve me next"** button on their order, or putting a cup down at the load station.
* Ready guests are served **first, in line order**. Someone who has not shown up keeps their place and is served when they arrive and tap "I'm here".
* A no-show who is actually being waited for is marked **missed** after `glass_wait_timeout_s` of waiting (180 s in the shipped config). The timer counts only time the machine genuinely waited for that guest.
* A cup put down without any tap counts for the guest at the head of the line.

### Limits and cancelling

* **Active orders per guest:** `max_active_orders_per_guest` (2 in the shipped config; 1 = "one drink at a time", 0 = no limit). It is counted by name (case-insensitive) **or** by phone.
* **Queue size:** `max_queue` (60 in the shipped `config.yaml`; the code's built-in default is 30). When it is full guests are told to try again in a few minutes.
* **Cancelling:** a guest can cancel their own order while it is queued or waiting for their cup, using the token their phone saved. Once pouring starts it cannot be cancelled. The host can cancel any order from Admin → **Queue**, and can clear the whole waiting queue there.

## 4. Calibration

Calibrate in this order. Everything is saved in the database as you go.

### 4a. Turntable (Admin → Turntable)

1. **Home** (Admin → Machine), then go to **stop 1**. Jog with the ±5°, ±1°, ±0.5° and ±0.1° buttons until the front puck is exactly where it should be, then **Set current position as station 1**. That is saved as the home offset and reused after every home.
2. For each station, **Go to stop**, nudge with ±0.1° until the puck is dead-centre under the nozzle (N) or the spin wheel (B), then **Save current position as this stop's offset**.
3. Steps per degree (default 53.333 for 200 steps × 16 microsteps × 6:1), cruise speed, acceleration and backlash overshoot are in the same tab. Moves always finish going the same way, and the table swings back and forth between stop 0 and stop 5 (it never circles).
4. **Manual mode** (the big button at the top of Machine and Turntable): jogging, Home, Go to and Test lap switch it on by themselves; while it is on, nothing else runs (no orders, no cup checks). Press **Exit manual** to go back to normal. Jogging with drinks on the table is refused.

### 4b. Scales (Admin → Scales tab)

1. Take everything off the pad (including the puck) and press **Tare**.
2. Put a known weight on it, type it in and press **Cal** (sets the scale factor).
3. A scale at **N** (pour) switches pours to **weight mode**; a scale at **S** (load) detects the glass and the pickup. The readings refresh every second while the page is open. Only the stations you have a load cell and HX711 at are enabled (S and N in the shipped config).

### 4c. Cup detection and the empty puck

The scales report the **whole weight on the pad**, so the machine needs to know what an empty puck weighs. A cup is "present" when

> reading ≥ empty-puck weight for that scale + cup minimum

(shipped values: empty puck 103 g, cup minimum 10 g, so a cup is present at 113 g and above; a puck with a 20 g cup reads about 123 g).

* **Best way:** put an **empty puck (no cup)** on the scale, wait until the reading is steady, and press **Use as empty puck** in that scale's row (Admin → Scales tab). This learns that scale's own value. **Do it again after any Tare.**
* **Settle / give up / readings in a row / stable within** (Admin → Scales tab → Cup detection) control how patient the check is: after the table stops it waits *Settle after move*, then needs *Readings in a row* readings above the limit that agree within *Stable within* grams, and only says "no cup" after *Give up after* seconds.
* **Known issue (workaround):** the **Save cup detection** button also sends the "Empty puck reads" number, and the software treats a typed number as "this applies to every scale", so it **erases the per-scale values you learned with "Use as empty puck"**. Until that is fixed: press **Save cup detection first**, *then* press **Use as empty puck** on each scale.

### 4d. Pumps (Admin → Pumps tab)

Each pump has an `ml/s` figure (seeded at 5.5 ml/s for the big pumps and 1.2 to 1.5 ml/s for the small ones). Calibrate every pump.

* **Cal by scale** (easiest): go to the pour station N, put a cup there, press it. The machine runs the pump for the calibration seconds, weighs what arrived and sets ml/s using that ingredient's density.
* **Cal by cup**: run the pump into a measuring cup for the calibration time, then type the measured ml into **Enter ml**.

**Speed row** (pumps on the PCA9685, `pca:N`, or an Octopus fan port, `fan:N`): `fast_duty` and `slow_duty` (1 to 255), `min_start_duty` (the lowest duty at which the pump reliably starts), `slow_ml_per_sec` and `slow_finish_ml` (the last few ml of each pour go at the slow speed). Buttons: **Run fast**, **Run slow**, **Cal slow** (calibrates the slow flow) and **Run at duty** (try any duty to find the stall point). Values save as you change them.

How a weighed pour works: with a scale at N and `pour_mode: auto`, the machine pours **one pump at a time, heaviest ingredient first**. Each pump's target is `ml × density` grams; it runs fast, switches to slow for the last `slow_finish_ml`, and stops `0.12 s` of flow early so the last drops land on target. Safety stops: no weight change for 4 s aborts the pour; a time limit of twice the estimate plus 2 s; and a final check that at least `verify_tolerance` (0.6, i.e. 60 %) of the target weight actually arrived. With no scale at N the pour is **timed** from ml/s instead.

## 5. Menu and recipes

* **Admin → Menu:** pick the menu profile (the shipped ones are `classic` and `christmas`), the seasonal theme, and the loadout.
* **Admin → Recipes:** add, edit, hide or delete drinks (ingredients in ml, ice option, optional spin-mix seconds). Edits are stored in the database, so updates do not overwrite them. **Ingredient catalog** at the bottom adds new ingredients; then assign them to a pump in the Bottle column. Water is in the catalog already.

## 6. Everyday running

* **Pause bar / Resume bar:** stops starting new drinks (drinks already on the table finish). Use it when you want a break.
* **Stop maintenance job:** stops a Prime/Run/Clean in progress.
* **⛔ E-STOP:** stops everything now (steppers quick-stop, all pumps off, motors released). The table is un-homed afterwards: **Release e-stop**, then **Home**.
* **Debug logging** (Admin → Machine): writes scale readings, cup-check decisions, Octopus G-code and pump events to the log. Watch it live over SSH with `journalctl -u cocktail -f`.
* **Kiosk view:** an iPad on the bar showing the table and the queue (Safari → Share → Add to Home Screen for full screen).

### Updating the software

```bash
cd ~/cocktail-machine && git pull && cd software && sudo bash deploy/install.sh && sudo systemctl restart cocktail
```

## 7. Troubleshooting

### QR code wrong, or "failed to fetch"

* The QR code encodes `public_url`. If it is blank (the shipped default) the app **guesses** the Pi's LAN address. On a Pi with both Wi-Fi and Ethernet, or after a router change, the guess can be wrong, and the phone shows an error or **"Failed to fetch"**.
* Find the address: `hostname -I` on the Pi, then `curl -s localhost:8000/api/info` (the `url` field is what the QR encodes).
* Set it explicitly (see [Changing settings that live in the config file](#changing-settings-that-live-in-the-config-file)): `public_url: "http://192.168.1.50:8000"`, ideally with a fixed IP or a DHCP reservation for the Pi on your router.
* The phone must be on the **same network** as the Pi (guest Wi-Fi with client isolation will block it).
* To check the app is alive: `curl -s http://localhost:8000/healthz` returns `{"ok":true,...}`. If that works from the Pi but not from a phone, it is the network; if it hangs, grab the logs below.

### The page loads, then "failed to fetch" starts, or the app seems to stop answering

1. `systemctl status cocktail` and `journalctl -u cocktail -n 200 --no-pager`.
2. `uptime` and `vcgencmd get_throttled` (should be `0x0`; anything else suggests a weak 5 V supply to the Pi).
3. If the service restarted, the log will show it (systemd restarts it after 2 s). If the **Pi itself** rebooted, `uptime` will be short.
4. Save the log: `journalctl -u cocktail --no-pager > ~/cocktail.log`.
5. `sudo systemctl restart cocktail` gets it going again. **TODO:** an intermittent stall was being investigated; the root cause is not recorded in this repo. If you see it, capture `healthz`, the journal and `py-spy dump --pid $(pgrep -f "python -m cocktail")` while it is stuck.

### "Cup detected" when there is no cup (or never detected)

* The puck's weight is not what the machine thinks. Empty the pad, wait for the reading to settle, and press **Use as empty puck** on that scale (after **Save cup detection**; see the known issue in 4c).
* If the load cell drifts, **Tare** first (pad empty), re-learn the empty puck, then check a real cup.
* If a cup is lighter than the cup minimum (10 g), lower **Cup must add at least**.
* Failed drinks show the measured grams against what was needed. Turn on Debug logging for the full picture.

### Nothing moves after boot

That is the design (bar paused, table assumed home). Check Admin → Turntable: if it says "NO - press Home", press Home. Then **Resume bar**.

### The table will not home

* Is the Octopus connected? Admin → **Octopus** shows the link, has a **Reconnect** and a port picker, and **Read M114 / M119** to see the endstop state (`x_min: TRIGGERED` when the switch is pressed).
* The spin arm must be **parked** before the table may turn. Admin → Spin-mix → **Park arm**.
* After a Marlin `M112` halt the Octopus must be reset (its reset button) and then Reconnect.

### A pump does not move, or moves too slowly

* Run it from the Pumps tab (**Run**). The PCA9685 channel for pump N is `pca:N-1`; the MOSFET board's input and 12 V must be connected.
* Raise `min_start_duty` if it stalls at the slow duty. A tube that is not primed will not pump: **Prime**.

### Guests cannot order ("queue is full", "you already have 2 drinks")

Those are the limits in section 3. The host can raise them in the config, or cancel orders in Admin → Queue.

### Something is wrong with a drink's size

Recalibrate the pump (4d) and check the density of the ingredient in the recipe. Weighed pours use the scale at N; check it is calibrated and tared (4b).
