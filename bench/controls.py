"""Grader controls: reference vs itself must pass; un-edited reference vs edited target must fail."""
import sys, time; import tasks_asm; from grade import *
for n in (sys.argv[1:] or [k for k in TASKS]):
    t = time.time(); r = {}
    for lab, ref, tgt in (("self", False, False), ("self_edit", True, True), ("stale", False, True)):
        P = params(n, ref); lo, hi = ref_bbox(n, ref)
        r[lab] = compare(n, lambda X: TASKS[n]["occ"](P, X), lo, hi, tgt)
    print(f"{n:10s} size {size(n):6.1f} self {r['self']['solved']} edit {r['self_edit']['solved']} stale {r['stale']['solved']} iou {r['stale']['iou']:.3f} feat {r['stale']['feat_err']:.2f}  {time.time()-t:.1f}s", flush=True)
