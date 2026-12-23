"""Grade the exported STL; if it fails and a STEP file exists, also grade a mesh made from the STEP file (OCCT sometimes meshes a correct in-memory loft wrongly)."""
import pathlib, subprocess, run_cad, grade
def dual(n, d, edit=False):
    d = pathlib.Path(d); g = grade.grade(n, str(d / "out.stl"), edit); g["via"] = "stl"; st = d / "out.step"
    if g["solved"] or not st.exists() or st.stat().st_size < 500: return g
    o = d / "step.stl"; o.unlink(missing_ok=True)
    subprocess.run(["timeout", "300", "prlimit", "--cpu=120", run_cad.PY, "-W", "ignore", str(pathlib.Path(__file__).parent / "stepmesh.py"), str(st), str(o), str(grade.size(n))], capture_output=True)
    if not o.exists() or o.stat().st_size < 100: return g
    h = grade.grade(n, str(o), edit); h["via"] = "step"
    if h["solved"]: h["stl_grade"] = {k: g.get(k) for k in ("iou", "feat_err", "bbox_err", "err")}; return h
    g["step_grade"] = {k: h.get(k) for k in ("iou", "feat_err", "bbox_err", "err")}; return g
