"""Share of correct single parts under looser and stricter limits (before the edit). Prints a table and writes LaTeX rows."""
import json, glob, collections, pathlib
TOOLS = ["cadquery", "build123d", "freecad", "solidcraft", "openscad", "xyzcadrs"]; LAB = dict(cadquery="CadQuery", build123d="build123d", freecad="FreeCAD", solidcraft="SolidCraft", openscad="OpenSCAD", xyzcadrs="xyzcadrs")
LIM = {"loose": (.95, .10, .03), "standard": (.97, .05, .015), "strict": (.985, .03, .0075)}; N = collections.Counter(); C = collections.Counter()
for f in glob.glob("results/*_r[123].jsonl"):
    if "qwen" in f: continue
    for l in open(f):
        r = json.loads(l); g = r["final"]; N[r["tool"]] += 1; best = [g] + [g[k] for k in ("step_grade",) if g.get(k)]
        for n, (a, b, c) in LIM.items(): C[r["tool"], n] += any(h.get("iou") is not None and h["iou"] >= a and h["feat_err"] <= b and h["bbox_err"] <= c for h in best)
rows = [f"{LAB[t]} & " + " & ".join(f"{100 * C[t, n] / N[t]:.0f}" for n in LIM) + r" \\" for t in TOOLS]; print("\n".join(rows)); pathlib.Path("../paper/full/table_sens.tex").write_text("\n".join(rows) + "\n")
