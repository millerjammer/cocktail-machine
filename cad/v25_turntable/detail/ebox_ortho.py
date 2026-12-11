"""Orthographic z-buffered renderer (numpy) for the ebox callout renders."""
import numpy as np
import matplotlib
from matplotlib import colors as mcolors

def cam_basis(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    # camera looks from direction d toward origin
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    fwd = -d
    up = np.array([0, 0, 1.0])
    right = np.cross(fwd, up); right /= np.linalg.norm(right)
    up2 = np.cross(right, fwd); up2 /= np.linalg.norm(up2)
    return right, up2, fwd

class Ortho:
    def __init__(self, elev, azim, px_per_mm, width_px, height_px, center=(0, 0, 0)):
        self.r, self.u, self.f = cam_basis(elev, azim)
        self.s = px_per_mm
        self.W, self.H = width_px, height_px
        self.c = np.asarray(center, float)
        self.img = np.zeros((height_px, width_px, 4))
        self.depth = np.full((height_px, width_px), np.inf)

    def project(self, pts):
        p = np.asarray(pts, float) - self.c
        x = p @ self.r; y = p @ self.u; z = p @ self.f
        return np.stack([self.W / 2 + x * self.s, self.H / 2 - y * self.s], -1), z

    def draw(self, tris, rgb, alpha=1.0, light=(0.35, -0.55, 0.75), ambient=0.42, write_depth=True):
        tris = np.asarray(tris, float)
        if len(tris) == 0:
            return
        p2, z = self.project(tris.reshape(-1, 3))
        p2 = p2.reshape(-1, 3, 2); z = z.reshape(-1, 3)
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
        n = n / ln
        L = np.array(light, float); L /= np.linalg.norm(L)
        # two-sided lighting (flip normals toward camera-ish)
        nd = np.abs(n @ L)
        shade = ambient + (1 - ambient) * nd
        base = np.array(mcolors.to_rgb(rgb)) if isinstance(rgb, str) else np.asarray(rgb, float)
        cols = np.clip(base[None, :] * shade[:, None], 0, 1)
        H, W = self.H, self.W
        for i in range(len(tris)):
            (x0, y0), (x1, y1), (x2, y2) = p2[i]
            xmin = max(int(np.floor(min(x0, x1, x2))), 0); xmax = min(int(np.ceil(max(x0, x1, x2))), W - 1)
            ymin = max(int(np.floor(min(y0, y1, y2))), 0); ymax = min(int(np.ceil(max(y0, y1, y2))), H - 1)
            if xmin > xmax or ymin > ymax:
                continue
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9:
                continue
            xs = np.arange(xmin, xmax + 1) + 0.5; ys = np.arange(ymin, ymax + 1) + 0.5
            X, Y = np.meshgrid(xs, ys)
            a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
            b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
            c = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            if not m.any():
                continue
            zz = a * z[i, 0] + b * z[i, 1] + c * z[i, 2]
            sub = self.depth[ymin:ymax + 1, xmin:xmax + 1]
            upd = m & (zz < sub)
            if not upd.any():
                continue
            if write_depth:
                sub[upd] = zz[upd]
            img = self.img[ymin:ymax + 1, xmin:xmax + 1]
            col = cols[i]
            if alpha >= 1.0:
                img[upd, :3] = col; img[upd, 3] = 1.0
            else:
                dst_a = img[upd, 3]
                out_a = alpha + dst_a * (1 - alpha)
                img[upd, :3] = (col * alpha + img[upd, :3] * dst_a[:, None] * (1 - alpha)) / out_a[:, None]
                img[upd, 3] = out_a

def tess(wp, tol=0.25):
    v, f = wp.val().tessellate(tol, 0.3)
    v = np.array([[p.x, p.y, p.z] for p in v], float)
    return v[np.asarray(f, int)]
