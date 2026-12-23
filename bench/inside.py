"""Point-in-mesh test: signed crossings of a vertical ray (equal to the winding number of a closed mesh). Lines on which the mesh is not closed fall back to the generalised winding number."""
import numpy as np, igl
from numba import njit
@njit(cache=True)
def _cnt(T, X, lo, h, n, start, idx, up, tot):
    for i in range(len(X)):
        px, py, pz = X[i]; a = int((px - lo[0]) / h[0]); b = int((py - lo[1]) / h[1])
        if px < lo[0] or py < lo[1] or a >= n or b >= n: continue
        c = a * n + b
        for k in range(start[c], start[c + 1]):
            t = T[idx[k]]; odd = False
            for e in range(3):
                x1, y1 = t[e, 0], t[e, 1]; f = (e + 1) % 3; x2, y2 = t[f, 0], t[f, 1]
                if (y1 > py) != (y2 > py):
                    if y1 > y2 or (y1 == y2 and x1 > x2): x1, y1, x2, y2 = x2, y2, x1, y1   # same arithmetic for both triangles at an edge
                    if px < x1 + (py - y1) * (x2 - x1) / (y2 - y1): odd = not odd
            if not odd: continue
            ux, uy, uz = t[1, 0] - t[0, 0], t[1, 1] - t[0, 1], t[1, 2] - t[0, 2]; vx, vy, vz = t[2, 0] - t[0, 0], t[2, 1] - t[0, 1], t[2, 2] - t[0, 2]
            nz = ux * vy - uy * vx
            if nz == 0: continue
            z = t[0, 2] - ((px - t[0, 0]) * (uy * vz - uz * vy) + (py - t[0, 1]) * (uz * vx - ux * vz)) / nz; s = 1 if nz > 0 else -1; tot[i] += s
            if z > pz: up[i] += s
@njit(cache=True)
def _bin(A, B, n):
    c = np.zeros(n * n + 1, np.int64)
    for q in range(2):
        if q == 1:
            for k in range(n * n - 1, -1, -1): c[k + 1] = c[k]
            c[0] = 0; c = np.cumsum(c); idx = np.empty(c[-1], np.int64); w = c[:-1].copy()
        for i in range(len(A)):
            for a in range(A[i, 0], B[i, 0] + 1):
                for b in range(A[i, 1], B[i, 1] + 1):
                    if q == 0: c[a * n + b] += 1
                    else: idx[w[a * n + b]] = i; w[a * n + b] += 1
    return c, idx
def inside(V, F, X):
    T = V[F].astype(float); lo = T[:, :, :2].min((0, 1)); hi = T[:, :, :2].max((0, 1)); n = int(np.clip(np.sqrt(len(F)), 16, 600)); h = (hi - lo) * (1 + 1e-9) / n + 1e-12
    A = np.clip((T[:, :, :2].min(1) - lo) / h, 0, n - 1).astype(np.int64); B = np.clip((T[:, :, :2].max(1) - lo) / h, 0, n - 1).astype(np.int64)
    s, idx = _bin(A, B, n); up = np.zeros(len(X), np.int64); tot = np.zeros(len(X), np.int64); _cnt(T, np.asarray(X, float), lo, h, n, s, idx, up, tot); r = up != 0
    bad = np.where(tot != 0)[0]
    if len(bad): r[bad] = np.abs(igl.fast_winding_number(V, F, X[bad])) > 0.5
    return r
