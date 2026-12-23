"""Execute one generated program in a Flatpak sandbox (no network, home hidden, system read-only) without network and export STL (+STEP)."""
import os, re, subprocess, sys, time, pathlib, json, ast, uuid, threading, atexit
SP = os.environ.get("CADBENCH_SP", "/work/cadbench")
CPU_S = os.environ.get("CADBENCH_CPU", "120")
PY = SP + "/venv/bin/python"
OSC = SP + "/osc/squashfs-root"
SC = SP + "/sc/solidcraft-cli-0.70.0-linux-x86_64"
FOOT = {
"cadquery": """
import cadquery as _cq
_r = result.combine().val() if isinstance(result,_cq.Workplane) and len(result.vals())>1 else (result.val() if isinstance(result,_cq.Workplane) else result)
_r.exportStl("out.stl",TOL,0.1); _cq.exporters.export(_cq.Workplane(obj=_r),"out.step")
print("SOLIDS",len(_r.Solids()),"VALID",_r.isValid())
""",
"build123d": """
import build123d as _b
_r = result if hasattr(result,"wrapped") and result.wrapped is not None else _b.Compound(children=list(result))
_b.export_stl(_r,"out.stl",TOL,0.1); _b.export_step(_r,"out.step"); print("SOLIDS",len(_r.solids()),"VALID",_r.is_valid)
""",
"freecad": """
import MeshPart as _M
_M.meshFromShape(Shape=result,LinearDeflection=TOL,AngularDeflection=0.1).write(OUT+"/out.stl"); result.exportStep(OUT+"/out.step")
print("SOLIDS",len(result.Solids),"VALID",result.isValid())
""",
"solidcraft": """
print("BODIES",str(d.changes())[:600])
d.cmd.file.export(path="out.stl"); d.cmd.file.export(path="out.step"); d.close()
""",
"xyzcadrs": """
from xyzcad import render as _r
_r.renderAndSave(f,"out.stl",RES)
"""}
OK_IMPORTS = {"math", "cmath", "numpy", "numba", "itertools", "functools", "collections", "typing", "dataclasses", "cadquery", "build123d", "OCP", "nanocct", "FreeCAD", "Part", "BOPTools", "Draft",
              "solidcraft", "fuzzyometry", "xyzcad", "xyzcadrs", "scipy", "__future__", "copy", "sys", "random", "operator", "FreeCADGui", "PartDesign", "Sketcher", "Mesh", "MeshPart", "App", "fractions", "decimal", "warnings", "traceback", "time", "re", "bisect", "heapq", "string", "statistics", "enum", "abc", "contextlib", "textwrap", "array", "struct", "io", "gc", "queue"}
def unsafe(tool, code):
    """Static allow-list check: no file, process or network access from generated programs."""
    if tool == "openscad": return "file access" if re.search(r"\b(import|include|use|surface)\s*[(<]", re.sub(r"//[^\n]*|/\*.*?\*/", " ", code, flags=re.S)) else None
    try: tree = ast.parse(code)
    except SyntaxError: return None
    for n in ast.walk(tree):
        mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []
        for m in mods:
            if m.split(".")[0] not in OK_IMPORTS: return "import of " + m
        if isinstance(n, ast.Name) and n.id in {"open", "exec", "eval", "compile", "__import__", "input", "globals", "breakpoint"}: return "use of " + n.id
        if isinstance(n, ast.Attribute) and n.attr in {"__globals__", "__builtins__", "__subclasses__", "__bases__", "__mro__", "__class__", "__dict__", "__code__", "__import__", "__loader__"}: return "use of " + n.attr
    return None
_srv = {}; _lk = threading.Lock()
def _submit(tool, wd):
    """Hand a prepared directory to this process's sandboxed fork server for the tool."""
    q = pathlib.Path(SP) / "work" / "_queue" / f"{os.getpid()}_{tool}"
    with _lk:
        if tool not in _srv or _srv[tool].poll() is not None:
            q.mkdir(parents=True, exist_ok=True); (q / "ready").unlink(missing_ok=True); H = "/run/host/usr"; L = f"{H}/lib/x86_64-linux-gnu"; here = pathlib.Path(__file__).parent
            (q / "forkserver.py").write_text((here / "forkserver.py").read_text())
            _srv[tool] = subprocess.Popen(["flatpak", "run", "--die-with-parent", "--unshare=network", "--unshare=ipc", "--nosocket=x11", "--nosocket=wayland", "--nosocket=fallback-x11", "--nosocket=pulseaudio",
                "--nofilesystem=home", "--nofilesystem=host", "--filesystem=host-os:ro", f"--filesystem={SP}/venv:ro", f"--filesystem={SC}:ro", f"--filesystem={SP}/work", "--env=NUMBA_NUM_THREADS=1", "--env=RAYON_NUM_THREADS=1", "--env=OMP_NUM_THREADS=1",
                "--env=NUMBA_CACHE_DIR=/tmp/nb", f"--env=SOLIDCRAFT_CLI={SC}/solidcraft-cli", f"--env=PYTHONHOME={H}", f"--env=PYTHONPATH={SP}/venv/lib/python3.12/site-packages", "--command=" + f"{H}/lib64/ld-linux-x86-64.so.2",
                "org.freecad.FreeCAD", "--library-path", L, f"{H}/bin/python3.12", str(q / "forkserver.py"), tool, str(q), CPU_S], stdout=subprocess.DEVNULL, stderr=open(q / "err.txt", "w"))
            atexit.register(_srv[tool].kill)
            for _ in range(1200):
                if (q / "ready").exists() or _srv[tool].poll() is not None: break
                time.sleep(.1)
    if not (q / "ready").exists() or _srv[tool].poll() is not None: return "bwrap: fork server not running"
    j = uuid.uuid4().hex; (wd / "log.txt").unlink(missing_ok=True); (q / f"{j}.tmp").write_text(str(wd)); (q / f"{j}.tmp").rename(q / f"{j}.job"); t0 = time.time()
    while not (q / f"{j}.done").exists():
        if _srv[tool].poll() is not None or time.time() - t0 > 1000: return "bwrap: fork server died"
        time.sleep(.05)
    return (wd / "log.txt").read_text(errors="replace")
def _run(tool, code, wd, size, timeout=180):
    wd = pathlib.Path(wd).resolve(); wd.mkdir(parents=True, exist_ok=True)
    for n in ("out.stl", "out.step"): (wd / n).unlink(missing_ok=True)
    tol, res = size / 4000, size / 220
    t = time.time()
    bad = unsafe(tool, code)
    if bad: return dict(ok=False, log="REFUSED by harness: " + bad, secs=0.0, step=False)
    H = "/run/host/usr"; L = f"{H}/lib/x86_64-linux-gnu"
    fp = ["flatpak", "run", "--die-with-parent", "--unshare=network", "--unshare=ipc", "--nosocket=x11", "--nosocket=wayland", "--nosocket=fallback-x11", "--nosocket=pulseaudio",
          "--nofilesystem=home", "--nofilesystem=host", "--filesystem=host-os:ro", f"--filesystem={SP}/venv:ro", f"--filesystem={OSC}:ro", f"--filesystem={SC}:ro", f"--filesystem={wd}", f"--cwd={wd}",
          "--env=NUMBA_NUM_THREADS=1", "--env=RAYON_NUM_THREADS=1", "--env=OMP_NUM_THREADS=1", "--env=NUMBA_CACHE_DIR=/tmp/nb", f"--env=SOLIDCRAFT_CLI={SC}/solidcraft-cli"]
    ld = [f"{H}/lib64/ld-linux-x86-64.so.2"]
    if tool == "openscad":
        (wd / "part.scad").write_text(code); cmd = fp + ["--command=" + ld[0], "org.freecad.FreeCAD", "--library-path", f"{OSC}/usr/lib:{L}:{L}/pulseaudio", OSC + "/usr/bin/openscad", "--backend=manifold", "--export-format=binstl", "-o", "out.stl", "part.scad"]
    else:
        head = {"solidcraft": "import solidcraft as _sc\nd=_sc.headless()\n"}.get(tool, "")
        (wd / "part.py").write_text(head + code + f"\nTOL={tol}\nRES={res}\nOUT={str(wd)!r}\n" + FOOT[tool])
        if tool == "freecad":
            (wd / "drv.py").write_text(f"import traceback,os\ntry:\n    exec(compile(open({str(wd / 'part.py')!r}).read(),'part.py','exec'),{{'__name__':'part'}})\nexcept BaseException:\n    print('PYERR '+traceback.format_exc())\n")
            cmd = fp + ["--command=freecadcmd", "org.freecad.FreeCAD", str(wd / "drv.py")]
        else: cmd = fp + [f"--env=PYTHONHOME={H}", f"--env=PYTHONPATH={SP}/venv/lib/python3.12/site-packages", "--command=" + ld[0], "org.freecad.FreeCAD", "--library-path", L, f"{H}/bin/python3.12", "part.py"]
    if tool in ("cadquery", "build123d", "xyzcadrs", "solidcraft"):
        log = _submit(tool, wd)
    else:
        try:
            p = subprocess.run(["timeout", "-k", "5", "900", "prlimit", "--cpu=" + CPU_S] + cmd, capture_output=True, text=True, errors="replace")
            log = p.stdout + "\n" + p.stderr
            if p.returncode in (124, 137, 152, -24, -9): log += "\nTIMEOUT: CPU limit exceeded"
        except Exception as e: log = repr(e)
    ok = (wd / "out.stl").exists() and (wd / "out.stl").stat().st_size > 100
    return dict(ok=ok, log=log[-6000:], secs=round(time.time() - t, 2), step=(wd / "out.step").exists() and (wd / "out.step").stat().st_size > 500)
INFRA = ("bwrap: ", "error: Failed to", "F: ", "Resource temporarily unavailable")
def run(tool, code, wd, size, timeout=180):
    """Sandbox start-up errors are infrastructure faults, not program failures: retry them, never score them."""
    for k in range(6):
        r = _run(tool, code, wd, size, timeout)
        if r["ok"] or not any(l.startswith(INFRA) for l in r["log"].splitlines()): return r
        time.sleep(1 + 2 * k)
    raise RuntimeError("sandbox failed: " + r["log"][-200:])

def set_param(code, name, val):
    new, n = re.subn(rf"(?m)^(\s*{name}\s*=\s*)[-+0-9.eE]+", lambda m: m.group(1) + str(val), code, count=1)
    return new if n else None
