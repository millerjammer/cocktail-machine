#!/usr/bin/env python3
"""Pi <-> BTT Octopus V1.1 UART + 5 V wiring diagram."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

OUT = "/workspace/cocktail-machine/docs/wiring/pi_octopus_uart_power.png"
W, H = 2000, 1400
fig = plt.figure(figsize=(W/100, H/100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
fig.patch.set_facecolor("white")

RED, BLK, BLUE, ORANGE = "#d62728", "#111111", "#1f5fd1", "#e07b00"
GREY = "#8a8f98"
PCB = "#1d1f24"

def txt(x, y, s, size=18, color="#111", ha="center", va="center", weight="normal", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontweight=weight, **kw)

def wire(pts, color, lw=7):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=5)

def box(x, y, w, h, fc, ec, lw=3, z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=10", fc=fc, ec=ec, lw=lw, zorder=z))

# ---------------- Title ----------------
txt(W/2, 40, "Raspberry Pi  ↔  BigTreeTech Octopus V1.1:  UART serial + 5 V power", 34, weight="bold")
txt(W/2, 80, "Serial: Octopus TFT header (USART1, PA9/PA10), 250000 baud     ·     Power: Octopus “Raspberry Pi” header J26     ·     top-side views", 19, color="#444")

# ================= Octopus board (locator) =================
BX0, BY0, S = 40, 140, 5.3
bx = lambda mm: BX0 + mm*S
by = lambda mm: BY0 + mm*S
ax.add_patch(FancyBboxPatch((BX0, BY0), 160*S, 100*S, boxstyle="round,pad=0,rounding_size=16", fc=PCB, ec="#000", lw=2, zorder=1))
for mx, my in [(5,5),(155,5),(5,95),(155,95)]:
    ax.add_patch(Circle((bx(mx), by(my)), 2.6*S, fc="#d9b25a", ec="#8a6d2b", zorder=2))
ax.add_patch(Rectangle((bx(0), by(12)), 11*S, 76*S, fc="#2f8f3a", ec="#1d5c24", zorder=2))
for i in range(9):
    ax.add_patch(Circle((bx(5.5), by(16 + i*8.5)), 2.2*S, fc="#cfd3d8", ec="#555", zorder=3))
txt(bx(5.5), by(50), "POWER IN", 12, color="white", weight="bold", rotation=90)
for i in range(8):
    x = 24 + i*15.2
    ax.add_patch(Rectangle((bx(x), by(3)), 11*S, 14*S, fc="#b8323a", ec="#6e1c22", zorder=2))
    txt(bx(x+5.5), by(10), f"M{i}", 12, color="white", weight="bold")
ax.add_patch(Rectangle((bx(62), by(38)), 20*S, 20*S, fc="#2b2e35", ec="#555", zorder=2))
txt(bx(72), by(48), "STM32\nF446", 12, color="#aeb3bb")
for i in range(4):
    ax.add_patch(Rectangle((bx(22 + i*13), by(90)), 11*S, 10*S, fc="#2f8f3a", ec="#1d5c24", zorder=2))
txt(bx(45), by(86), "HE0–3", 11, color="#c9ccd1")
for i in range(8):
    ax.add_patch(Rectangle((bx(72 + i*6.5), by(92)), 4.5*S, 8*S, fc="#222", ec="#666", zorder=2))
txt(bx(95), by(87), "FAN0–7", 11, color="#c9ccd1")
ax.add_patch(Rectangle((bx(154), by(34)), 6*S, 12*S, fc="#c9ccd1", ec="#555", zorder=2))
txt(bx(146), by(40), "USB-C", 12, color="#c9ccd1", ha="right")
ax.add_patch(Rectangle((bx(150), by(56)), 10*S, 10*S, fc="#c9ccd1", ec="#555", zorder=2))
ax.add_patch(Rectangle((bx(146), by(78)), 14*S, 14*S, fc="#9ea3aa", ec="#555", zorder=2))
for i, n in enumerate(["EXP1", "EXP2"]):
    ax.add_patch(Rectangle((bx(88 + i*19), by(66)), 16*S, 20*S, fc="#25282e", ec="#555", zorder=2))
    txt(bx(96 + i*19), by(76), n, 11, color="#c9ccd1")
ax.add_patch(Rectangle((bx(150), by(15)), 6*S, 6*S, fc="#d0d0d0", ec="#555", zorder=2))
txt(bx(80), 116, "① Find the headers on the Octopus (top view)", 21, weight="bold")

P = 2.54*S
def hbg(x, y, cols, rows, color):
    ax.add_patch(Rectangle((x - 0.45*P, y - 0.45*P), (cols-1)*P + 0.9*P, (rows-1)*P + 0.9*P, fc="#0c0d10", ec=color, lw=3, zorder=3))
tft_x, tft_y0 = bx(131.5), by(8.0)
hbg(tft_x, tft_y0, 1, 5, "#3fb6e8")
for i in range(5):
    y = tft_y0 + i*P
    if i == 0: ax.add_patch(Rectangle((tft_x-5, y-5), 10, 10, fc="#f4d77a", ec="#000", lw=1.2, zorder=4))
    else: ax.add_patch(Circle((tft_x, y), 5, fc="#e6c15a", ec="#000", zorder=4))
bl_x = bx(139.5)
hbg(bl_x, tft_y0, 1, 5, "#9fd8ee")
for i in range(5):
    ax.add_patch(Circle((bl_x, tft_y0+i*P), 4.5, fc="#777", zorder=4))
j_x0, j_y0 = bx(129.6), by(27.0)
hbg(j_x0 + P/2, j_y0, 2, 5, "#b58cff")
for r in range(5):
    for c in range(2):
        x = j_x0 + c*P; y = j_y0 + r*P
        if r == 0 and c == 0: ax.add_patch(Rectangle((x-5.5, y-5.5), 11, 11, fc="#f4d77a", ec="#000", lw=1.2, zorder=4))
        else: ax.add_patch(Circle((x, y), 5, fc="#e6c15a", ec="#000", zorder=4))
txt(tft_x, tft_y0 + 4*P + 22, "TFT", 14, color="#3fb6e8", weight="bold")
txt(j_x0 - 14, j_y0 + 2*P, "J26", 15, color="#b58cff", weight="bold", ha="right")

# ================= Enlarged TFT detail =================
tx0, ty0, tp = 985, 215, 50
box(930, 130, 520, 318, "#f3fbff", "#3fb6e8")
txt(1190, 160, "② TFT header (J70) — serial", 22, weight="bold", color="#1273a0")
tft_rows = [("RST", "leave unconnected", GREY),
            ("PA10 (RX)", "← from Pi TXD (pin 8)", ORANGE),
            ("PA9 (TX)", "→ to Pi RXD (pin 10)", BLUE),
            ("GND", "→ Pi GND (pin 9)", BLK),
            ("5V", "leave unconnected", GREY)]
tft_d = []
for i, (n, use, col) in enumerate(tft_rows):
    y = ty0 + i*tp
    tft_d.append(y)
    if i == 0: ax.add_patch(Rectangle((tx0-12, y-12), 24, 24, fc="#f4d77a", ec="#000", lw=2, zorder=4))
    else: ax.add_patch(Circle((tx0, y), 12, fc="#e6c15a", ec="#000", zorder=4))
    c = col if col != GREY else "#666"
    txt(tx0+24, y, n, 21, ha="left", weight="bold", color=c)
    txt(1438, y, use, 16, ha="right", color=c, style="italic")
txt(tx0, ty0, "1", 11, color="#333", zorder=6)

# ================= Enlarged J26 detail =================
jx0, jy0, jp = 1130, 560, 46
box(930, 480, 520, 380, "#f8f4ff", "#b58cff")
txt(950, 510, "③ “Raspberry Pi” header J26 (5 V)", 22, weight="bold", color="#6a3fc0", ha="left")
jl = ["5V", "GND", "GND", "GND", "PD6 (RX2)"]
jr = ["5V", "GND", "GND", "GND", "PD5 (TX2)"]
j26_d = {}
for r in range(5):
    y = jy0 + r*jp
    col = RED if r == 0 else (BLK if r < 4 else GREY)
    c = col if col != GREY else "#777"
    for cc in range(2):
        pin = 2*r + 1 + cc
        x = jx0 + cc*jp
        j26_d[pin] = (x, y)
        if pin == 1: ax.add_patch(Rectangle((x-12, y-12), 24, 24, fc="#f4d77a", ec="#000", lw=2, zorder=4))
        else: ax.add_patch(Circle((x, y), 12, fc="#e6c15a", ec="#000", zorder=4))
        txt(x, y, str(pin), 11, color="#333", zorder=6)
    txt(jx0-26, y, jl[r], 20, ha="right", weight="bold", color=c)
    txt(jx0+jp+26, y, jr[r], 20, ha="left", weight="bold", color=c)
txt(1190, jy0 + 4*jp + 40, "PD5 / PD6 are USART2 — NOT used for serial", 16, color="#6a3fc0", style="italic")
txt(1190, jy0 + 4*jp + 66, "▢ = pin 1 (5V)        pin numbers from the schematic", 13, color="#555")

# leader lines board -> details
ax.annotate("", xy=(930, 290), xytext=(tft_x + 12, tft_y0 + 2*P),
            arrowprops=dict(arrowstyle="-", color="#3fb6e8", lw=2.5, ls=(0, (6, 4))), zorder=3)
ax.annotate("", xy=(930, 670), xytext=(j_x0 + P + 12, j_y0 + 2*P),
            arrowprops=dict(arrowstyle="-", color="#b58cff", lw=2.5, ls=(0, (6, 4))), zorder=3)

# ================= Raspberry Pi header =================
XO, XE, PY0, PP = 1660, 1706, 225, 34
box(XO-26, PY0-26, (XE-XO)+52, 19*PP+52, "#e3e6ea", "#555", z=2)
odd = {1:"3V3",3:"GPIO2 (SDA)",5:"GPIO3 (SCL)",7:"GPIO4",9:"GND",11:"GPIO17",13:"GPIO27",15:"GPIO22",17:"3V3",
       19:"GPIO10",21:"GPIO9",23:"GPIO11",25:"GND",27:"GPIO0",29:"GPIO5",31:"GPIO6",33:"GPIO13",35:"GPIO19",37:"GPIO26",39:"GND"}
even = {2:"5V",4:"5V",6:"GND",8:"GPIO14 (TXD)",10:"GPIO15 (RXD)",12:"GPIO18",14:"GND",16:"GPIO23",18:"GPIO24",20:"GND",
        22:"GPIO25",24:"GPIO8",26:"GPIO7",28:"GPIO1",30:"GND",32:"GPIO12",34:"GND",36:"GPIO16",38:"GPIO20",40:"GPIO21"}
HL = {2:RED, 4:RED, 6:BLK, 14:BLK, 9:BLK, 8:ORANGE, 10:BLUE}
pi = {}
for k in range(20):
    y = PY0 + k*PP
    po, pe = 2*k+1, 2*k+2
    pi[po] = y; pi[pe] = y
    for p, x in ((po, XO), (pe, XE)):
        col = HL.get(p)
        if p == 1: ax.add_patch(Rectangle((x-11, y-11), 22, 22, fc="#f4d77a", ec="#fff", lw=1.5, zorder=4))
        else: ax.add_patch(Circle((x, y), 11, fc="#d8b24a", ec="#333" if col else "#555", lw=1, zorder=4))
        if col: ax.add_patch(Circle((x, y), 17, fc="none", ec=col, lw=4.5, zorder=6))
        txt(x, y, str(p), 10.5, color="#222", zorder=7)
    if po in HL or po == 1:
        if po == 9:
            txt(1630, y - 20, "9  GND", 17, ha="right", color=BLK, weight="bold")
        else:
            txt(XO-30, y, f"{odd[po]}  {po}", 17, ha="right", color=HL.get(po, "#8a6d2b"), weight="bold")
    if pe in HL:
        txt(XE+30, y, f"{pe}  {even[pe]}", 17, ha="left", color=HL.get(pe, "#333"), weight="bold")
txt(1988, 132, "④ Raspberry Pi 40-pin header", 22, weight="bold", ha="right")
txt(1683, 164, "pin 1 = ▢ square pad (3V3)", 15, color="#555")

# ================= Wires =================
# Even Pi pins are fed from the centre channel between the two pin columns; the
# feed enters that channel sideways through the gap BETWEEN pin rows, so nothing
# runs across the top of the header or over the pin-1 caption.
XR = 1450
XM = (XO + XE) / 2
HL_LEFT = XO - 26

def dot(x, y, color):
    ax.add_patch(Circle((x, y), 7, fc=color, ec="white", lw=1.5, zorder=8))

def feed_even(pts, lane, gap_y, targets, color, lw=7):
    """polyline pts (from detail edge) ending at (lane, gap_y); lane goes to gap_y;
    then into the centre channel at gap_y, along the channel to each target pin, stub right."""
    p = list(pts) + [(lane, gap_y)]
    wire(p, color, lw)
    ys = [pi[t] for t in targets]
    wire([(lane, gap_y), (XM, gap_y)], color, lw)
    lo, hi = min(ys + [gap_y]), max(ys + [gap_y])
    if hi - lo > 0.5:
        ax.plot([XM, XM], [lo, hi], color=color, lw=lw, solid_capstyle="round", zorder=5)
    for t in targets:
        ax.plot([XM, XE], [pi[t], pi[t]], color=color, lw=lw, solid_capstyle="butt", zorder=5)
        dot(XE, pi[t], color)

mid = lambda a_, b_: (pi[a_] + pi[b_]) / 2
yA, yB, yG = tft_d[1], tft_d[2], tft_d[3]

# --- serial crossover: orange leaves PA10 (upper), drops past the blue wire from PA9 (lower)
LO = 1500   # orange vertical
LB = 1526   # blue lane
LS = 1576   # serial GND lane
# orange: PA10 -> LO -> down to below blue -> right to lane 1550 -> down to gap between pins 6/8 -> channel -> pin 8
wire([(XR, yA), (LO, yA), (LO, yB + 40), (1532, yB + 40), (1532, mid(6, 8))], ORANGE)
wire([(1550, mid(6, 8)), (XM, mid(6, 8)), (XM, pi[8]), (XE, pi[8])], ORANGE)
dot(XE, pi[8], ORANGE)
# blue: PA9 -> LB -> down to gap between pins 10/12 -> channel -> pin 10
wire([(XR, yB), (LB, yB), (LB, mid(10, 12))], BLUE)
wire([(LB, mid(10, 12)), (XM, mid(10, 12)), (XM, pi[10]), (XE, pi[10])], BLUE)
dot(XE, pi[10], BLUE)
# serial GND -> pin 9 (odd, left column): straight in from the left at the pin row
wire([(XR, yG), (LS, yG), (LS, pi[9]), (XO, pi[9])], BLK, 6)
dot(XO, pi[9], BLK)
txt(1492, 640, "serial wires" + chr(10) + "cross here", 16, color="#444", style="italic", ha="left")

# --- power from J26
# 5V: lane 1466, down to gap between pins 2/4, into channel, pins 2 and 4
feed_even([(XR, j26_d[2][1]), (1466, j26_d[2][1])], 1466, mid(2, 4), [2, 4], RED)
# GND: lane 1478, down to gap between pins 12/14, into channel, pins 6 and 14
feed_even([(XR, j26_d[4][1]), (1478, j26_d[4][1])], 1478, mid(12, 14), [6, 14], BLK, 6)

# ================= Bottom: legend, table, notes, official crop =================
LY = 915
ax.plot([0, W], [LY-22, LY-22], color="#ccc", lw=2)
leg = [(RED, "5 V power"), (BLK, "GND"), (BLUE, "Octopus TX → Pi RX"), (ORANGE, "Pi TX → Octopus RX")]
x = 50
for col, name in leg:
    ax.plot([x, x+60], [LY+6, LY+6], color=col, lw=8, solid_capstyle="round")
    t = txt(x+72, LY+6, name, 18, ha="left", weight="bold")
    fig.canvas.draw()
    bb = t.get_window_extent()
    x = bb.x1 * (W / fig.bbox.width) + 55
ax.add_patch(Rectangle((x, LY-4), 20, 20, fc="#f4d77a", ec="#000", lw=2))
txt(x+30, LY+6, "= pin 1 (square pad)", 18, ha="left")

TX, TY = 40, 950
cols_w = [300, 330, 140]
rows = [
    ("Octopus", "Raspberry Pi", "Wire", None),
    ("TFT  PA9 (TX)", "pin 10  GPIO15 RXD", "blue", BLUE),
    ("TFT  PA10 (RX)", "pin 8  GPIO14 TXD", "orange", ORANGE),
    ("TFT  GND", "pin 9  GND", "black", BLK),
    ("TFT  5V, RST", "— leave unconnected", "—", None),
    ("J26  5V (pins 1, 2)", "pins 2 and 4  (5V)", "red", RED),
    ("J26  GND (pins 3–8)", "pins 6 and 14  (GND)", "black", BLK),
    ("J26  PD6, PD5 (USART2)", "— not used", "—", None),
]
rh = 42
for i, (a_, b_, c_, col) in enumerate(rows):
    y = TY + i*rh
    fc = "#e8eef7" if i == 0 else ("#ffffff" if i % 2 else "#f6f6f6")
    ax.add_patch(Rectangle((TX, y), sum(cols_w), rh, fc=fc, ec="#bbb", lw=1))
    xx = TX
    for j, (val, w) in enumerate(zip((a_, b_, c_), cols_w)):
        if j == 2 and col:
            ax.plot([xx+18, xx+58], [y+rh/2, y+rh/2], color=col, lw=8, solid_capstyle="round")
            txt(xx+68, y+rh/2, val, 18, ha="left")
        else:
            txt(xx+14, y+rh/2, val, 18, ha="left", weight="bold" if i == 0 else "normal")
        xx += w

NX = 845
txt(NX, TY+14, "Notes", 22, weight="bold", ha="left")
notes = [
    "Both boards use 3.3 V logic: no level shifter needed.",
    "TX goes to RX: the serial wires cross (blue / orange).",
    "5 V power wires: 24 AWG or thicker, kept short.",
    "Do NOT use the Pi's own USB-C power supply at the same time.",
    "Leave the USB cable between the Pi and Octopus unplugged.",
    "The Pi only gets power while the Octopus main supply is on.",
    "Octopus 5 V regulator is rated 8 A (BTT manual).",
    "J26 also has PD5/PD6 (USART2); firmware uses USART1 on TFT.",
]
for i, n in enumerate(notes):
    y = TY + 50 + i*36
    ax.add_patch(Circle((NX+8, y), 5, fc="#333"))
    txt(NX+26, y, n, 17, ha="left")

from PIL import Image as PILImage
crop = PILImage.open("/workspace/cocktail-machine/docs/wiring/octopus_pinout_crop_tft_j26_legends.png")
iw = 330
ih = iw * crop.height / crop.width
ix = 1655
iy = TY + 4
ax.imshow(crop, extent=(ix, ix+iw, iy+ih, iy), zorder=2)
ax.add_patch(Rectangle((ix, iy), iw, ih, fc="none", ec="#888", lw=2, zorder=3))
txt(ix + iw, iy + ih + 18, "Official BTT pin map (crop)", 14, color="#555", ha="right")
print("inset bottom", iy+ih+30)

fig.savefig(OUT, dpi=100)
print("saved", OUT)
