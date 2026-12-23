"""Grade every stored record again from its exported files (after any grader change). usage: regrade.py file.jsonl"""
import json, sys, pathlib, run_cad, grade; from concurrent.futures import ThreadPoolExecutor; from dual import dual; from tasks import TASKS
f = pathlib.Path(sys.argv[1]); R = [json.loads(l) for l in open(f)]
def ok(g): return bool((g or {}).get("solved"))
def fix(r):
    n, t = r["task"], r["tool"]; wd = f"{run_cad.SP}/work/{r['model']}_r{r['rep']}/{t}/{n}"; L = r["rounds"][-1]
    if not L["ok"]: return
    a = ok(r["final"]), ok(r["edit"]); g = dual(n, f"{wd}/{len(r['rounds']) - 1}")
    v0, v1 = r["final"].get("volume"), g.get("volume")
    if v0 and v1 and g["via"] == r["final"].get("via", "stl") and abs(v0 - v1) > 1e-6 * abs(v0): print("MISMATCH", r["model"], t, n, v0, v1, flush=True); return
    e = r["edit"]
    if ok(g):
        if e is None:
            c = run_cad.set_param(L["code"], *TASKS[n]["edit"])
            if c is None: e = dict(solved=False, err="constant not found")
            else: q = run_cad.run(t, c, f"{wd}/edit", grade.size(n)); e = dual(n, f"{wd}/edit", True) if q["ok"] else dict(solved=False, err="no mesh", log=q["log"][-500:])
        elif e.get("err") is None: e = dual(n, f"{wd}/edit", True)
    else: e = None
    r["final"] = L["grade"] = g; r["edit"] = e; b = ok(g), ok(e)
    if a != b: print(r["model"], r["rep"], t, n, a, "->", b, {k: round(g.get(k, 9), 4) for k in ("iou", "feat_err", "bbox_err")}, flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(fix, R))
f.write_text("".join(json.dumps(r) + "\n" for r in R)); print("done", f, len(R), flush=True)
