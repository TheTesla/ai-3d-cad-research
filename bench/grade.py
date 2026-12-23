"""Kernel-independent grading: compare the exported mesh with the analytic occupancy function."""
import json, pathlib
import numpy as np, trimesh, igl
from scipy.stats import qmc
from tasks import TASKS
from inside import inside
def load_stl(path):
    """Fast reader: binary STL as triangle soup (the winding number needs no welding); anything else via trimesh."""
    b = open(path, "rb").read(); n = int.from_bytes(b[80:84], "little") if len(b) > 84 else -1
    if len(b) == 84 + 50 * n:
        T = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)["v"].astype(float)
        return T.reshape(-1, 3), np.arange(3 * n, dtype=np.int64).reshape(-1, 3)
    m = trimesh.load(path, force="mesh"); return np.asarray(m.vertices, float), np.asarray(m.faces, np.int64)
_mem = {}
def _ref(name, key):
    """Reference bounding box, cached in memory and on disk."""
    k = json.dumps([name, key]); f = pathlib.Path(__file__).parent / "ref_bbox.json"
    if not _mem and f.exists(): _mem.update(json.loads(f.read_text()))
    if k not in _mem: _mem[k] = [v.tolist() for v in _ref_compute(name, key)]
    return np.array(_mem[k][0]), np.array(_mem[k][1])
def _ref_compute(name, key):
    T = TASKS[name]; P = dict(key); lo, hi = map(np.array, T["loose"](P)); lo = lo.astype(float); hi = hi.astype(float)
    U = qmc.Sobol(3, seed=1).random(2 ** 20); X = lo + U * (hi - lo); X = X[T["occ"](P, X)]
    # Global sampling misses thin tips: refine every extreme by a local search around the outermost points.
    out = np.array([X.min(0), X.max(0)]); rng = np.random.default_rng(1); W = (hi - lo).max()
    for i in range(3):
        for s in (0, 1):
            sg = 2 * s - 1; Y = X[np.argsort(-sg * X[:, i])[:200]]; r = 0.05 * W
            while r > 2e-6 * W:
                C = (Y[rng.integers(len(Y), size=20000)] + rng.uniform(-r, r, (20000, 3)) * np.where(rng.random((20000, 3)) < .5, 1, .05)); C = np.r_[Y, C[T["occ"](P, C)]]
                Y = C[np.argsort(-sg * C[:, i])[:200]]; r *= .7
            out[s, i] = Y[0, i]
    return out[0], out[1]
def params(name, edited=False):
    P = dict(TASKS[name]["params"])
    if edited: k, v = TASKS[name]["edit"]; P[k] = v
    return P
def ref_bbox(name, edited=False): return _ref(name, tuple(sorted(params(name, edited).items())))
def size(name): lo, hi = ref_bbox(name); return float((hi - lo).max())
def compare(name, inside, blo, bhi, edited=False, n=2 ** 16):
    T = TASKS[name]; P = params(name, edited); lo, hi = ref_bbox(name, edited)
    L, H = np.minimum(lo, blo), np.maximum(hi, bhi); pad = 0.01 * (H - L)
    X = L - pad + qmc.Sobol(3, seed=2).random(n) * (H - L + 2 * pad)
    Q = [X] + [np.array(l, float) + qmc.Sobol(3, seed=3 + i).random(2 ** 12) * (np.array(h, float) - np.array(l, float)) for i, (l, h) in enumerate(T["feats"](P))]
    A = np.concatenate(Q); a, b = T["occ"](P, A), inside(A); iou = (a[:n] & b[:n]).sum() / max((a[:n] | b[:n]).sum(), 1)
    fe = (a[n:] != b[n:]).reshape(-1, 2 ** 12).mean(1).tolist()
    bb = float(max(np.abs(lo - blo).max(), np.abs(hi - bhi).max()) / (hi - lo).max())
    return dict(iou=float(iou), feat_err=max(fe), bbox_err=bb, solved=bool(iou >= 0.97 and max(fe) <= 0.05 and bb <= 0.015))
def grade(name, stl, edited=False):
    try:
        V, F = load_stl(stl)
        if len(F) < 4 or not np.isfinite(V).all(): return dict(solved=False, err="empty mesh")
        ins = lambda X: inside(V, F, X)
        r = compare(name, ins, V.min(0), V.max(0), edited)
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N = np.cross(B - A, C - A) / 2
        gap = float(np.linalg.norm(N.sum(0)) / np.linalg.norm(N, axis=1).sum())
        r.update(open_area=gap, volume=float(abs(np.einsum("ij,ij->i", A, N).sum() / 3)), tris=len(F), bbox=[V.min(0).round(3).tolist(), V.max(0).round(3).tolist()])
        return r
    except Exception as e: return dict(solved=False, err=repr(e)[:300])
