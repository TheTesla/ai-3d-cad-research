"""Overlap and connectivity of the assembly references, normal and edited. usage: asmcheck.py assembly"""
import sys, itertools, numpy as np; from scipy.stats import qmc; from scipy.ndimage import label
import tasks_asm, grade; from tasks import TASKS; from tasks_asm import ASM
n = sys.argv[1]
for e in (False, True):
    B = {p: grade.ref_bbox(f"{n}.{p}", e) for p in ASM[n]["parts"]}; P = grade.params(f"{n}.{ASM[n]['parts'][0]}", e)
    for a, b in itertools.combinations(B, 2):
        lo, hi = np.maximum(B[a][0], B[b][0]), np.minimum(B[a][1], B[b][1])
        if (hi <= lo).any(): continue
        X = lo + qmc.Sobol(3, seed=1).random(2 ** 19) * (hi - lo); k = (TASKS[f"{n}.{a}"]["occ"](P, X) & TASKS[f"{n}.{b}"]["occ"](P, X)).mean()
        if k > 0: print(n, "edit" if e else "base", "OVERLAP", a, b, "mm3", round(k * np.prod(hi - lo), 4))
    for p, (lo, hi) in B.items():
        h = (hi - lo).max() / 180; G = np.stack(np.meshgrid(*[np.arange(lo[i] - h, hi[i] + 2 * h, h) for i in range(3)], indexing="ij"), -1); F = G.reshape(-1, 3)
        o = np.concatenate([TASKS[f"{n}.{p}"]["occ"](P, F[k:k + 50000]) for k in range(0, len(F), 50000)]).reshape(G.shape[:3]); c = np.sort(np.bincount(label(o)[0].ravel())[1:])[::-1]
        print(n, "edit" if e else "base", p, "box", lo.round(2).tolist(), hi.round(2).tolist(), "pieces", c[:3].tolist(), flush=True)
