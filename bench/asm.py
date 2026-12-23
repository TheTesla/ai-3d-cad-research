"""Run and grade multi-part programs. Reuses the sandbox of run_cad.py; every part is exported and graded on its own, then all pairs are checked for interference."""
import itertools, pathlib, shutil, numpy as np, igl; from scipy.stats import qmc
import run_cad, grade, cheats, tasks_asm; from dual import dual; from tasks_asm import ASM
LOOP = "\nimport os as _os\nfor _n in PNAMES:\n    _os.makedirs(OUT+'/'+_n,exist_ok=True); _d=OUT+'/'+_n+'/'; _t=SIZES[_n]/4000\n    try:\n"
END = "\n    except Exception as _e: print('PART',_n,'FAILED',repr(_e)[:400])\nopen(OUT+'/out.stl','w').write('x'*200)\n"
FOOT = {
"cadquery": "import cadquery as _cq" + LOOP + "        _r=parts[_n]; _r=(_r.combine().val() if len(_r.vals())>1 else _r.val()) if isinstance(_r,_cq.Workplane) else (_r.toCompound() if isinstance(_r,_cq.Assembly) else _r); _r.exportStl(_d+'out.stl',_t,0.1); _cq.exporters.export(_cq.Workplane(obj=_r),_d+'out.step')" + END,
"build123d": "import build123d as _b" + LOOP + "        _r=parts[_n]; _r=_r if getattr(_r,'wrapped',None) is not None else _b.Compound(children=list(_r)); _b.export_stl(_r,_d+'out.stl',_t,0.1); _b.export_step(_r,_d+'out.step')" + END,
"freecad": "import MeshPart as _M" + LOOP + "        _r=parts[_n]; _M.meshFromShape(Shape=_r,LinearDeflection=_t,AngularDeflection=0.1).write(_d+'out.stl'); _r.exportStep(_d+'out.step')" + END,
"solidcraft": "print('BODIES',str(d.changes())[:900])" + LOOP + "        d.cmd.file.export(path=_d+'out.stl',bodies=[_n]); d.cmd.file.export(path=_d+'out.step',bodies=[_n])" + END + "d.close()\n",
"xyzcadrs": "from xyzcad import render as _r" + LOOP + "        _r.renderAndSave(globals()['f_'+_n],_d+'out.stl',SIZES[_n]/220)" + END}
run_cad.FOOT.update({k: "\n" + v for k, v in FOOT.items()})
HOW = {"python": 'The design consists of several separate parts. Assign a dictionary to the variable `parts` (not `result`): parts = {"name": shape, ...} with exactly the part names given; every shape is one solid in its assembled position.',
"solidcraft": "The design consists of several separate parts. The session must end with exactly one body per part, and each body must have exactly the part name given (body_name=...); every body is one solid in its assembled position. Pass body_name for new bodies, and name the target body when joining or cutting so that other parts are not changed (solid.combine with target and tools does that).",
"openscad": 'The design consists of several separate parts. The harness sets the variable PART to one part name at a time and runs the program once per part. Write one module per part and end the program with: if (PART=="name1") name1(); if (PART=="name2") name2(); ... with exactly the part names given. Every part is one solid in its assembled position. Do not assign PART yourself.',
"xyzcadrs": "The design consists of several separate parts. Instead of f, define one numba function per part, named f_<part name>(p), with exactly the part names given; each describes one connected body in its assembled position."}
def system(tool):
    s = cheats.system(tool)
    for a, b in ((" The final part must be assigned to the variable `result` (a Workplane or Shape with one solid).", ""), (" The final part must be assigned to the variable `result` (a Part/Solid/Compound with one solid).", ""), (" The final part must be assigned to the variable `result` (a Part.Shape with one solid).", ""),
                 (" The design must end with exactly one body, the part.", ""), ("The whole program is the part; top-level objects are fused implicitly. ", ""), ("Define exactly:", "For a single part this looks as follows:"), ("builds the requested part.", "builds the requested assembly.")): s = s.replace(a, b)
    assert "`result`" not in s; return s + "\n\nAssembly output:\n" + HOW.get(tool, HOW["python"])
def run(tool, code, wd, name, sizes=None):
    names = ASM[name]["parts"] if name in ASM else list(sizes); sizes = sizes or {p: grade.size(f"{name}.{p}") for p in names}; wd = pathlib.Path(wd); shutil.rmtree(wd, ignore_errors=True); log = ""; secs = 0
    if tool == "openscad":
        for p in names:
            r = run_cad.run(tool, code + f'\nPART="{p}";\n', wd / p, sizes[p]); secs += r["secs"]
            if not r["ok"]: log += f"PART {p} FAILED\n" + r["log"][-500:] + "\n"
            if "TIMEOUT" in r["log"] or "REFUSED" in r["log"]: break
    else: r = run_cad.run(tool, code + f"\nPNAMES={names!r}\nSIZES={sizes!r}\n", wd, 100); log, secs = r["log"], r["secs"]
    have = [p for p in names if (wd / p / "out.stl").exists() and (wd / p / "out.stl").stat().st_size > 100]
    return dict(ok=len(have) == len(names), have=have, log=log, secs=round(secs, 1), step=all((wd / p / "out.step").exists() for p in names))
def score(name, wd, have, edit=False):
    wd = pathlib.Path(wd); G = {p: dual(f"{name}.{p}", wd / p, edit) if p in have else dict(solved=False, err="no mesh") for p in ASM[name]["parts"]}; M = {}; inter = {}
    for p in have:
        try: M[p] = grade.load_stl(str(wd / p / ("step.stl" if G[p].get("via") == "step" else "out.stl")))
        except Exception: pass
    for a, b in itertools.combinations(M, 2):
        lo, hi = np.maximum(M[a][0].min(0), M[b][0].min(0)), np.minimum(M[a][0].max(0), M[b][0].max(0))
        if (hi <= lo).any(): continue
        X = lo + qmc.Sobol(3, seed=5).random(2 ** 15) * (hi - lo); k = np.logical_and(*[grade.inside(*M[q], X) for q in (a, b)]).mean() * np.prod(hi - lo)
        v = k / max(min(G[q].get("volume") or 1e9 for q in (a, b)), 1e-9)
        if v > 1e-5: inter[f"{a}+{b}"] = round(float(v), 5)
    ok = [p for p in G if G[p]["solved"]]; fits = len(M) == len(G) and max(inter.values(), default=0) <= 0.005
    return dict(solved=len(ok) == len(G) and fits, n_ok=len(ok), n=len(G), fits=fits, interference=inter, parts=G)
