import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyBboxPatch, Circle

INK = "#1C2428"
BG = "#FBF9F5"
SUGG = "#D6336C"      # suggested / no port
HINGE = "#6A1B9A"
PORT = "#0B4F9C"

plt.rcParams["font.family"] = "IBM Plex Sans"

def composite(o):
    import matplotlib.colors as mc
    bg = np.array(mc.to_rgb(BG))
    img = o.img.copy(); a = img[..., 3:4]
    return img[..., :3] * a + bg * (1 - a)

class Fig:
    def __init__(self, W, H):
        self.W, self.H = W, H
        dpi = 100
        self.fig = plt.figure(figsize=(W / dpi, H / dpi), dpi=dpi, facecolor=BG)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W); self.ax.set_ylim(H, 0)
        self.ax.axis("off"); self.ax.set_facecolor(BG)

    def paste(self, img, x, y):
        h, w = img.shape[:2]
        self.ax.imshow(img, extent=(x, x + w, y + h, y), interpolation="bilinear", zorder=1)
        return x, y

    def text(self, x, y, s, size=30, color=INK, weight="normal", ha="left", va="top", **kw):
        return self.ax.text(x, y, s, fontsize=size, color=color, weight=weight, ha=ha, va=va, zorder=6, **kw)

    def badge(self, x, y, label, color=PORT, r=30, size=30):
        self.ax.add_patch(Circle((x, y), r, fc=color, ec="white", lw=3, zorder=8))
        self.ax.text(x, y, str(label), fontsize=size, color="white", weight="bold", ha="center", va="center", zorder=9)

    def leader(self, p_from, p_to, color=PORT, lw=3.5, ls="-", dot=True):
        self.ax.annotate("", xy=p_to, xytext=p_from,
                         arrowprops=dict(arrowstyle="-", color=color, lw=lw, ls=ls,
                                         shrinkA=0, shrinkB=0), zorder=5,
                         )
        # white halo
        self.ax.plot([p_from[0], p_to[0]], [p_from[1], p_to[1]], color="white", lw=lw + 4, ls="-", zorder=4, solid_capstyle="round")
        self.ax.plot([p_from[0], p_to[0]], [p_from[1], p_to[1]], color=color, lw=lw, ls=ls, zorder=5, solid_capstyle="round")
        if dot:
            self.ax.add_patch(Circle(p_to, 9, fc=color, ec="white", lw=2.5, zorder=7))

    def tag(self, x, y, s, color=INK, size=28, ha="center", va="center", ec=None):
        t = self.ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, zorder=7,
                         bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=ec or color, lw=2, alpha=0.95))
        return t

    def save(self, path):
        self.fig.savefig(path, dpi=100, facecolor=BG)
        plt.close(self.fig)
