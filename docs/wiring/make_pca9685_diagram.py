#!/usr/bin/env python3
"""Raspberry Pi <-> PCA9685 16-channel PWM board: I2C wiring diagram."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

OUT = "/workspace/cocktail-machine/docs/wiring/pi_pca9685_i2c.png"
W, H = 2000, 1400
fig = plt.figure(figsize=(W/100, H/100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
fig.patch.set_facecolor("white")

RED, BLK = "#d62728", "#111111"
V33 = "#e07b00"
SDA = "#1f5fd1"
SCL = "#1e9e4a"
PURPLE = "#6a3fc0"
BROWN = "#7a4a21"
YELLOW = "#d4a800"
PCB = "#1f5fa8"
GREYTXT = "#7a7e86"

def txt(x, y, s, size=18, color="#111", ha="center", va="center", weight="normal", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontweight=weight, **kw)

def wire(pts, color, lw=7, z=5, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=z, ls=ls)

def box(x, y, w, h, fc, ec, lw=3, z=2, rs=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={rs}", fc=fc, ec=ec, lw=lw, zorder=z))

def dot(x, y, color):
    ax.add_patch(Circle((x, y), 7, fc=color, ec="white", lw=1.5, zorder=8))

def pad(x, y, s=6):
    ax.add_patch(Rectangle((x-s, y-s), 2*s, 2*s, fc="#e6c15a", ec="#000", lw=0.8, zorder=4))

# ---------------- Title ----------------
txt(W/2, 38, "Raspberry Pi  \u2194  PCA9685 16-channel PWM board:  I\u00b2C wiring (spin-arm servo)", 30, weight="bold")
txt(W/2, 76, "I\u00b2C bus 1: SDA = GPIO2 (pin 3), SCL = GPIO3 (pin 5)     \u00b7     PCA9685 at address 0x40, 50 Hz     \u00b7     top-side views", 19, color="#444")

# ================= MCP23017 (left, shared I2C via daisy chain) =================
box(30, 262, 240, 215, "#f8f4ff", PURPLE, lw=2.5, z=2)
txt(150, 290, "MCP23017", 20, weight="bold", color=PURPLE)
txt(150, 316, "port expander @ 0x20", 15, color=PURPLE)
txt(150, 340, "(pump MOSFETs)", 14, color="#555", style="italic")
mcp = {}
for i, s in enumerate(["VCC", "GND", "SDA", "SCL"]):
    y = 372 + i*28
    ax.add_patch(Circle((252, y), 8, fc="#e6c15a", ec="#000", zorder=4))
    txt(238, y, s, 16, ha="right", weight="bold")
    mcp[s] = (252, y)
txt(156, 500, "daisy-chain from the PCA9685's", 14, color=PURPLE)
txt(156, 520, "other header (same SDA / SCL)", 14, color=PURPLE)

# ================= PCA9685 board =================
BX0, BY0, BW, BH = 400, 215, 760, 300
BX1, BY1 = BX0+BW, BY0+BH
ax.add_patch(FancyBboxPatch((BX0, BY0), BW, BH, boxstyle="round,pad=0,rounding_size=12", fc=PCB, ec="#0d3a6e", lw=2, zorder=1))
for mx, my in [(BX0+22, BY0+22), (BX1-22, BY0+22), (BX0+22, BY1-22), (BX1-22, BY1-22)]:
    ax.add_patch(Circle((mx, my), 9, fc="#d8c48a", ec="#6b5a2a", zorder=2))
    ax.add_patch(Circle((mx, my), 4.5, fc="white", zorder=3))
txt(780, 125, "\u2460 PCA9685 16-channel PWM board (top view)", 22, weight="bold")
txt(780, 153, "blue Adafruit / HiLetgo style \u00b7 the same 6 signals are on both short ends", 16, color="#444")

ax.add_patch(Rectangle((630, 345), 100, 70, fc="#15171b", ec="#000", zorder=2))
ax.add_patch(Circle((642, 357), 4, fc="#555", zorder=3))
txt(680, 380, "PCA9685", 14, color="#c9ccd1", weight="bold")

SIGS = ["GND", "OE", "SCL", "SDA", "VCC", "V+"]
HP = 38
hy0 = 240
LX, RX = 445, 1115
hdr = {}
for side, hx in (("L", LX), ("R", RX)):
    ax.add_patch(Rectangle((hx-17, hy0-17), 34, 5*HP+34, fc="#0c0d10", ec="#777", lw=1.5, zorder=3))
    for i, s in enumerate(SIGS):
        y = hy0 + i*HP
        hdr[(side, s)] = (hx, y)
        ax.add_patch(Circle((hx, y), 9, fc="#e6c15a", ec="#000", zorder=4))
        ax.add_patch(Circle((hx, y), 4, fc="#111", zorder=4))
        if side == "L":
            txt(hx+26, y, s, 18, ha="left", color="white", weight="bold")
        else:
            txt(hx-26, y, s, 18, ha="right", color="white", weight="bold")

# address jumpers A0-A5 (open)
for i in range(6):
    x = 590 + i*70
    ax.add_patch(Rectangle((x-22, 230), 44, 22, fc="#c9a64a", ec="#6b5a2a", zorder=3))
    ax.add_patch(Rectangle((x-17, 235), 13, 12, fc="#e6c15a", zorder=4))
    ax.add_patch(Rectangle((x+4, 235), 13, 12, fc="#e6c15a", zorder=4))
    txt(x, 265, f"A{i}", 13, color="white", weight="bold")
txt(765, 318, "A0\u2013A5 jumpers open  \u2192  address 0x40", 16, color="#ffe08a", weight="bold")

# V+ screw terminal (openings face the bottom edge)
ax.add_patch(Rectangle((770, 392), 180, 58, fc="#2f8f3a", ec="#1d5c24", lw=2, zorder=3))
term = {}
for s, xx in (("V+", 815), ("GND", 905)):
    ax.add_patch(Rectangle((xx-30, 437), 60, 13, fc="#1d5c24", zorder=3))
    ax.add_patch(Circle((xx, 424), 15, fc="#c9ccd1", ec="#555", lw=1.5, zorder=4))
    ax.add_patch(Circle((xx, 424), 6.5, fc="#3a3a3a", zorder=5))
    txt(xx, 405, s, 13, color="white", weight="bold")
    term[s] = (xx, 450)

# 16 servo channels along the bottom edge
CH_X0, CH_P = 475, 40.6
chx = {i: CH_X0 + i*CH_P for i in range(16)}
rowy = {"PWM": 470, "V+": 486, "GND": 502}
for i in range(16):
    for yy in rowy.values():
        pad(chx[i], yy, 5.5)
    txt(chx[i], 456, str(i), 12, color="white", weight="bold")
txt(960, 536, "servo headers 0\u201315: PWM / V+ / GND", 15, color="#333", ha="left")

# ================= Raspberry Pi header =================
XOUT, XIN = 1530, 1576          # left column = even pins (board edge), right column = odd pins (inner)
HP0, PP = 200, 30
ax.add_patch(Rectangle((XOUT-22, HP0-26), (XIN-XOUT)+44, 19*PP+50, fc="#e3e6ea", ec="#555", lw=3, zorder=2))
odd = {1:"3V3",3:"GPIO2 SDA",5:"GPIO3 SCL",7:"GPIO4",9:"GND",11:"GPIO17",13:"GPIO27",15:"GPIO22",17:"3V3",
       19:"GPIO10",21:"GPIO9",23:"GPIO11",25:"GND",27:"GPIO0",29:"GPIO5",31:"GPIO6",33:"GPIO13",35:"GPIO19",37:"GPIO26",39:"GND"}
even = {2:"5V",4:"5V",6:"GND",8:"GPIO14 TXD",10:"GPIO15 RXD",12:"GPIO18",14:"GND",16:"GPIO23",18:"GPIO24",20:"GND",
        22:"GPIO25",24:"GPIO8",26:"GPIO7",28:"GPIO1",30:"GND",32:"GPIO12",34:"GND",36:"GPIO16",38:"GPIO20",40:"GPIO21"}
NEW = {1: V33, 3: SDA, 5: SCL, 25: BLK}
NEWLBL = {1: "\u2190 VCC (3.3 V, NOT 5 V)", 3: "\u2190 SDA", 5: "\u2190 SCL",
          25: "\u2190 GND (any GND pin OK)"}
USED_E = {2: "5V from Octopus J26", 4: "5V from Octopus J26", 6: "GND from Octopus J26", 14: "GND from Octopus J26",
          8: "Octopus UART (TFT PA10)", 10: "Octopus UART (TFT PA9)"}
piy = {}
for k in range(20):
    y = HP0 + k*PP
    po, pe = 2*k+1, 2*k+2
    piy[po] = piy[pe] = y
    for p, x in ((pe, XOUT), (po, XIN)):
        if p == 1:
            ax.add_patch(Rectangle((x-11, y-11), 22, 22, fc="#f4d77a", ec="#333", lw=1.2, zorder=4))
        else:
            ax.add_patch(Circle((x, y), 11, fc="#d8b24a", ec="#555", lw=1, zorder=4))
        if p in USED_E or p == 9:
            ax.add_patch(Circle((x, y), 11, fc="#a7abb2", ec="#6b6f76", lw=1, zorder=5))
        if p in NEW:
            ax.add_patch(Circle((x, y), 17, fc="none", ec=NEW[p], lw=4.5, zorder=6))
        txt(x, y, str(p), 9.5, color="#222", zorder=7)
    if po in NEW:
        txt(XIN+30, y, f"{po}  {odd[po]}", 17, ha="left", color=NEW[po], weight="bold")
        off = {1: 125, 3: 215, 5: 215, 25: 140}[po]
        txt(XIN+off, y, NEWLBL[po], 16, ha="left", color=NEW[po])

txt(1990, 118, "\u2461 Raspberry Pi 40-pin header (top view)", 22, weight="bold", ha="right")
txt(1553, 152, "\u25a1 pin 1 = 3V3, microSD end", 14, color="#555")
txt(1553, 812, "left column = even pins (board edge)", 13, color="#555")
txt(1553, 832, "right column = odd pins (inner row)", 13, color="#555")
box(1640, 600, 345, 190, "#f4f5f6", "#9a9ea5", lw=2, z=2)
ax.add_patch(Circle((1662, 624), 9, fc="#a7abb2", ec="#6b6f76", zorder=3))
txt(1680, 624, "Grey = already used", 15, ha="left", weight="bold", color="#444")
key = [("2, 4", "5V from J26 (Pi power)"),
       ("6, 14", "GND from J26"),
       ("8", "GPIO14 TXD \u2192 TFT PA10"),
       ("10", "GPIO15 RXD \u2190 TFT PA9"),
       ("9", "GND \u2194 TFT GND (serial)")]
for i, (p_, s_) in enumerate(key):
    y = 656 + i*26
    txt(1660, y, p_, 15, ha="left", weight="bold", color="#555")
    txt(1746, y, s_, 15, ha="left", color="#555")

# ================= Wires PCA RIGHT header -> Pi =================
RXE = RX + 9
mid = lambda a, b: (piy[a] + piy[b]) / 2
XM = (XOUT + XIN) / 2

def to_inner(src_pts, gap_y, pin, color, lw=7):
    wire(list(src_pts) + [(XM, gap_y)], color, lw)
    wire([(XM, gap_y), (XM, piy[pin]), (XIN, piy[pin])], color, lw)
    dot(XIN, piy[pin], color)

to_inner([(RXE, hdr[("R","GND")][1]), (1380, hdr[("R","GND")][1]), (1380, mid(23, 25))], mid(23, 25), 25, BLK, 6)
to_inner([(RXE, hdr[("R","SCL")][1]), (1402, hdr[("R","SCL")][1]), (1402, mid(3, 5))], mid(3, 5), 5, SCL)
to_inner([(RXE, hdr[("R","SDA")][1]), (1424, hdr[("R","SDA")][1]), (1424, mid(1, 3))], mid(1, 3), 3, SDA)
to_inner([(RXE, hdr[("R","VCC")][1]), (1446, hdr[("R","VCC")][1]), (1446, HP0-16)], HP0-16, 1, V33)

# OE unconnected on the right header
ox, oy = hdr[("R", "OE")]
wire([(ox+9, oy), (1185, oy)], "#999", 3, ls=(0, (3, 3)))
txt(1192, oy-2, "\u2715", 20, color="#c00", ha="left", weight="bold")
txt(1218, oy, "OE open", 13, color="#555", ha="left")

# ================= Daisy chain: PCA LEFT header -> MCP23017 =================
wire([(LX-9, hdr[("L","SDA")][1]), (320, hdr[("L","SDA")][1]), (320, mcp["SDA"][1]), (mcp["SDA"][0]+8, mcp["SDA"][1])], SDA, 5)
wire([(LX-9, hdr[("L","SCL")][1]), (345, hdr[("L","SCL")][1]), (345, mcp["SCL"][1]), (mcp["SCL"][0]+8, mcp["SCL"][1])], SCL, 5)

# ================= Servo on channel 0 =================
sx = chx[0]
SVX, SVY, SVW, SVH = 40, 640, 250, 120
box(SVX, SVY, SVW, SVH, "#3a3f47", "#111", lw=2, z=2, rs=8)
ax.add_patch(Circle((SVX+SVW-45, SVY-4), 22, fc="#e8e8e8", ec="#333", lw=2, zorder=3))
ax.add_patch(FancyBboxPatch((SVX+SVW-51, SVY-58), 12, 56, boxstyle="round,pad=0,rounding_size=5", fc="#e8e8e8", ec="#333", lw=2, zorder=3))
txt(SVX+105, SVY+36, "Spin-arm servo", 18, color="white", weight="bold")
txt(SVX+105, SVY+62, "MG996R, on ch 0", 15, color="white")
txt(SVX+105, SVY+90, "signal / red / brown", 13, color="#ffd966")
wire([(sx, rowy["PWM"]+6), (sx, 575), (300, 575), (300, SVY+30), (SVX+SVW, SVY+30)], YELLOW, 6)
wire([(sx, rowy["V+"]+6), (sx, 600), (320, 600), (320, SVY+60), (SVX+SVW, SVY+60)], RED, 6)
wire([(sx, rowy["GND"]+6), (sx, 625), (340, 625), (340, SVY+90), (SVX+SVW, SVY+90)], BROWN, 6)
txt(330, 556, "signal", 14, color="#9a7a00", ha="left", weight="bold")
txt(350, 586, "red (+)", 14, color=RED, ha="left", weight="bold")
txt(362, 644, "brown (\u2212)", 14, color=BROWN, ha="left", weight="bold")

# ================= Servo supply: 6 V buck -> V+ terminal =================
BKX, BKY, BKW, BKH = 640, 660, 250, 120
box(BKX, BKY, BKW, BKH, "#eef6ee", "#2f8f3a", lw=2.5, z=2)
txt(BKX+BKW/2, BKY+30, "12 \u2192 6 V buck", 19, weight="bold", color="#1d5c24")
txt(BKX+BKW/2, BKY+56, "servo supply", 15, color="#1d5c24")
txt(BKX+BKW/2, BKY+84, "+6 V        GND", 16, weight="bold")
bk_p, bk_g = (BKX+70, BKY), (BKX+180, BKY)
wire([(term["V+"][0], BY1), (term["V+"][0], 600), (bk_p[0], 600), bk_p], RED, 6)
wire([(term["GND"][0], BY1), (term["GND"][0], 625), (bk_g[0], 625), bk_g], BLK, 6)
txt(term["V+"][0]-12, 575, "+6 V", 14, color=RED, ha="right", weight="bold")
txt(term["GND"][0]+12, 575, "GND", 14, color=BLK, ha="left", weight="bold")

box(600, 800, 330, 76, "#f7f7f7", "#888", lw=2, z=2)
txt(765, 820, "Common ground (star)", 16, weight="bold")
txt(765, 842, "buck GND, PCA9685 GND and Pi GND", 14)
txt(765, 862, "meet at the Wago GND bus", 14)

# ================= Bottom: legend, table, notes =================
LY = 905
ax.plot([0, W], [LY-18, LY-18], color="#ccc", lw=2)
leg = [(V33, "3.3 V logic (VCC)"), (BLK, "GND"), (SDA, "SDA"), (SCL, "SCL"), (RED, "V+ / servo +"),
       (YELLOW, "servo signal"), (BROWN, "servo \u2212")]
x = 40
fig.canvas.draw()
for col, name in leg:
    ax.plot([x, x+56], [LY+4, LY+4], color=col, lw=8, solid_capstyle="round")
    t = txt(x+68, LY+4, name, 17, ha="left", weight="bold")
    bb = t.get_window_extent()
    x = bb.x1 * (W / fig.bbox.width) + 46
ax.add_patch(Rectangle((x, LY-6), 20, 20, fc="#f4d77a", ec="#333", lw=1.5))
txt(x+28, LY+4, "= pin 1", 17, ha="left")
ax.add_patch(Circle((x+130, LY+4), 10, fc="#a7abb2", ec="#6b6f76"))
txt(x+148, LY+4, "= already used", 17, ha="left")

TX, TY = 40, 945
cols_w = [290, 360, 130]
rows = [
    ("PCA9685", "Raspberry Pi", "Wire", None),
    ("VCC (logic)", "pin 1   3V3", "orange", V33),
    ("GND", "pin 25   GND", "black", BLK),
    ("SDA", "pin 3   GPIO2 SDA", "blue", SDA),
    ("SCL", "pin 5   GPIO3 SCL", "green", SCL),
    ("OE", "\u2014 leave unconnected", "\u2014", None),
    ("V+ (screw terminal)", "6 V buck +  (not Pi 5 V)", "red", RED),
    ("GND (screw terminal)", "6 V buck GND / star GND", "black", BLK),
    ("ch 0  PWM / V+ / GND", "spin-arm servo", "yel/red/brn", None),
    ("other header SDA, SCL", "MCP23017 SDA, SCL (0x20)", "blue/green", None),
]
rh = 42
for i, (a_, b_, c_, col) in enumerate(rows):
    y = TY + i*rh
    fc = "#e8eef7" if i == 0 else ("#ffffff" if i % 2 else "#f6f6f6")
    ax.add_patch(Rectangle((TX, y), sum(cols_w), rh, fc=fc, ec="#bbb", lw=1))
    xx = TX
    for j, (val, w) in enumerate(zip((a_, b_, c_), cols_w)):
        if j == 2 and col:
            ax.plot([xx+14, xx+48], [y+rh/2, y+rh/2], color=col, lw=8, solid_capstyle="round")
            txt(xx+56, y+rh/2, val, 16, ha="left")
        elif j == 2 and c_ == "yel/red/brn":
            for k, cc in enumerate((YELLOW, RED, BROWN)):
                ax.plot([xx+14+k*16, xx+26+k*16], [y+rh/2, y+rh/2], color=cc, lw=8, solid_capstyle="butt")
        elif j == 2 and c_ == "blue/green":
            ax.plot([xx+14, xx+30], [y+rh/2, y+rh/2], color=SDA, lw=8, solid_capstyle="butt")
            ax.plot([xx+32, xx+48], [y+rh/2, y+rh/2], color=SCL, lw=8, solid_capstyle="butt")
        else:
            txt(xx+14, y+rh/2, val, 17, ha="left", weight="bold" if i == 0 else "normal")
        xx += w

NX = 860
txt(NX, TY+14, "Notes", 22, weight="bold", ha="left")
notes = [
    "VCC must be 3.3 V (pin 1 or 17). On 5 V the",
    "   I\u00b2C lines would be pulled to 5 V, which",
    "   the Pi's GPIO can't take.",
    "GND: pin 25. Any Pi GND pin works; 6, 9 and",
    "   14 are already used by the Octopus.",
    "OE: leave unconnected. The on-board pull-",
    "   down keeps the outputs enabled.",
    "V+ powers only the servo rail. Never feed",
    "   it from the Pi's 5 V. Its GND must be",
    "   common with the Pi (star ground).",
    "Address 0x40: leave A0\u2013A5 jumpers open.",
    "Pins 3 and 5 are shared with the MCP23017",
    "   (0x20). Daisy-chaining through the",
    "   PCA9685's second header is fine.",
]
for i, n in enumerate(notes):
    y = TY + 46 + i*29
    if not n.startswith("   "):
        ax.add_patch(Circle((NX+8, y), 5, fc="#333"))
    txt(NX+26, y, n.strip() if n.startswith("   ") else n, 16, ha="left")

VX, VY, VW, VH = 1490, 945, 480, 400
box(VX, VY, VW, VH, "#fffbea", "#d4a800", lw=2.5, z=2)
txt(VX+20, VY+28, "Check the I\u00b2C bus", 21, weight="bold", ha="left")
steps = ["sudo raspi-config", "  \u2192 Interface Options \u2192 I2C \u2192 Yes", "sudo apt install -y i2c-tools", "i2cdetect -y 1"]
yy = VY+70
for s in steps:
    ax.add_patch(Rectangle((VX+20, yy-15), VW-40, 30, fc="#f1f1f1", ec="#ccc", lw=1, zorder=3))
    txt(VX+32, yy, s, 16, ha="left", family="monospace", zorder=4)
    yy += 38
txt(VX+20, yy+14, "Should show  40  (PCA9685)", 17, ha="left", weight="bold")
txt(VX+20, yy+42, "and  20  (MCP23017).", 17, ha="left", weight="bold")
txt(VX+20, yy+76, "Nothing shown? Check VCC, GND,", 15, ha="left", color="#444")
txt(VX+20, yy+98, "SDA and SCL, then reboot.", 15, ha="left", color="#444")

fig.savefig(OUT, dpi=100)
print("saved", OUT)
