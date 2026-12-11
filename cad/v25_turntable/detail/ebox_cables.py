import numpy as np, cadquery as cq

def _basis(t):
    t = t / np.linalg.norm(t)
    a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
    n = np.cross(t, a); n /= np.linalg.norm(n)
    b = np.cross(t, n)
    return n, b

def tube(points, r, nseg=14):
    """Smooth round cable through points (spline path)."""
    pts = [cq.Vector(*map(float, p)) for p in points]
    path = cq.Edge.makeSpline(pts) if len(pts) > 2 else cq.Edge.makeLine(pts[0], pts[-1])
    p0 = np.array(points[0], float)
    # tangent at start
    t = np.array(points[1], float) - p0
    n, b = _basis(t)
    prof = cq.Wire.makeCircle(r, cq.Vector(*p0), cq.Vector(*t))
    s = cq.Solid.sweep(prof, [], cq.Wire.assembleEdges([path]), makeSolid=True, isFrenet=True)
    return cq.Workplane("XY").newObject([s])

def ribbon(points, width, thick, up_hint=(0, 0, 1)):
    """Flat ribbon cable along a spline; width direction ⟂ path and up_hint."""
    pts = [cq.Vector(*map(float, p)) for p in points]
    path = cq.Edge.makeSpline(pts) if len(pts) > 2 else cq.Edge.makeLine(pts[0], pts[-1])
    p0 = np.array(points[0], float); t = np.array(points[1], float) - p0; t /= np.linalg.norm(t)
    u = np.array(up_hint, float); u = u - (u @ t) * t
    if np.linalg.norm(u) < 1e-6:
        u = np.array([1.0, 0, 0]); u = u - (u @ t) * t
    u /= np.linalg.norm(u)
    w = np.cross(t, u); w /= np.linalg.norm(w)
    hw, ht = width / 2, thick / 2
    c = [p0 + w * hw + u * ht, p0 - w * hw + u * ht, p0 - w * hw - u * ht, p0 + w * hw - u * ht]
    poly = cq.Wire.makePolygon([cq.Vector(*map(float, q)) for q in c], close=True)
    s = cq.Solid.sweep(poly, [], cq.Wire.assembleEdges([path]), makeSolid=True, isFrenet=False)
    return cq.Workplane("XY").newObject([s])
