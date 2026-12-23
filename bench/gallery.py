"""Contact sheets for visual checking: reference + every tool (columns) x model (rows). usage: gallery.py REP task..."""
import glob, json, os, pathlib, sys
import numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy, numpy_to_vtkIdTypeArray
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw, ImageFont
import grade, run_cad
from tasks import TASKS
rep = sys.argv[1]; OUT = pathlib.Path(__file__).parent.parent / "gallery"; OUT.mkdir(exist_ok=True)
TOOLS = ["cadquery", "build123d", "freecad", "solidcraft", "openscad", "xyzcadrs"]; MODELS = ["haiku", "sonnet", "opus"]
W = 300; font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14); bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
VIEW = dict(shelf=(1, -1.6, .6), vise_jaw=(.7, -1.5, .7), brick=(1, -1.3, -1.1), knob=(1, -1.2, -1.1), drone_arm=(1.2, -1, .8), wing=(-.8, -1.2, .9), pump_impeller=(.6, -.8, 1.4), turbine=(.8, -1, 1.2), wind_rotor=(.4, -.9, 1.3), extrusion_screw=(1, -.6, .5), robot_arm=(.9, -1.4, .7), tool_changer=(.5, -1, 1.3), heat_exchanger=(1, -1.2, .8))
def poly(V, F):
    p = vtk.vtkPolyData(); q = vtk.vtkPoints(); q.SetData(numpy_to_vtk(V, deep=1)); p.SetPoints(q)
    c = vtk.vtkCellArray(); c.SetCells(len(F), numpy_to_vtkIdTypeArray(np.c_[np.full(len(F), 3), F].astype(np.int64).ravel(), deep=1)); p.SetPolys(c); return p
def shot(p, lo, hi, view, color):
    cl = vtk.vtkCleanPolyData(); cl.SetInputData(p); n = vtk.vtkPolyDataNormals(); n.SetInputConnection(cl.GetOutputPort()); n.SetFeatureAngle(28); n.SplittingOn(); n.ConsistencyOff()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort()); m.ScalarVisibilityOff(); a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*color); a.GetProperty().SetAmbient(.25); a.GetProperty().SetDiffuse(.8)
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1); r.AddActor(a); w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetMultiSamples(8); w.SetSize(W, W); w.AddRenderer(r)
    c = (lo + hi) / 2; v = np.array(view, float); v /= np.linalg.norm(v); cam = r.GetActiveCamera(); cam.SetFocalPoint(*c); cam.SetPosition(*(c + v * 10 * np.linalg.norm(hi - lo))); cam.SetViewUp(0, 0, 1); cam.ParallelProjectionOn()
    cam.SetParallelScale(np.linalg.norm(hi - lo) * .5); r.ResetCameraClippingRange(); w.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(w); f.ReadFrontBufferOff(); f.Update(); o = f.GetOutput(); d = o.GetDimensions()
    return Image.fromarray(vtk_to_numpy(o.GetPointData().GetScalars()).reshape(d[1], d[0], -1)[::-1, :, :3].copy())
def refmesh(n):
    lo, hi = grade.ref_bbox(n); h = (hi - lo).max() / 190; lo = lo - 3 * h; d = np.ceil((hi + 3 * h - lo) / h).astype(int) + 1
    g = np.stack(np.meshgrid(*[lo[i] + h * np.arange(d[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    o = np.zeros(len(g)); 
    for s in ((-.25,) * 3, (.25,) * 3, (.25, -.25, .25), (-.25, .25, -.25)): o += np.concatenate([TASKS[n]["occ"](grade.params(n), g[k:k + 50000] + h * np.array(s)) for k in range(0, len(g), 50000)])
    o = gaussian_filter(o.reshape(d) / 4, .6); im = vtk.vtkImageData(); im.SetDimensions(*d.tolist()); im.SetSpacing(h, h, h); im.SetOrigin(*lo)
    im.GetPointData().SetScalars(numpy_to_vtk(o.ravel(order="F"), deep=1)); f = vtk.vtkFlyingEdges3D(); f.SetInputData(im); f.SetValue(0, .5); f.Update(); return f.GetOutput()
recs = {}
for f in glob.glob(str(pathlib.Path(__file__).parent / f"results/*_r{rep}.jsonl")):
    for l in open(f): r = json.loads(l); recs[r["model"], r["tool"], r["task"]] = r
for n in sys.argv[2:]:
    lo, hi = grade.ref_bbox(n); view = VIEW.get(n, (1, -1.2, .9)); S = Image.new("RGB", (W * 7, 40 + 3 * (W + 24)), "white"); D = ImageDraw.Draw(S)
    S.paste(shot(refmesh(n), lo, hi, view, (.62, .62, .62)), (0, 64)); D.text((10, 10), f"{n}: reference", fill="black", font=bold)
    for j, t in enumerate(TOOLS):
        D.text((W * (j + 1) + 10, 10), t, fill="black", font=bold)
        for i, m in enumerate(MODELS):
            r = recs.get((m, t, n)); x, y = W * (j + 1), 40 + i * (W + 24)
            if not r: D.text((x + 10, y), f"{m}: pending", fill="#888", font=font); continue
            g = r["final"]; ok = g.get("solved"); p = f"{run_cad.SP}/work/{m}_r{rep}/{t}/{n}/{len(r['rounds']) - 1}/{'step' if g.get('via') == 'step' else 'out'}.stl"
            lab = f"{m}: " + ("OK" if ok else "FAIL") + (f"  IoU {g['iou']:.3f}" if "iou" in g else "  no solid") + ("" if not ok else "  edit " + ("OK" if r["edit"]["solved"] else "FAIL"))
            if r["rounds"][-1]["ok"] and os.path.exists(p):
                S.paste(shot(poly(*grade.load_stl(p)), lo, hi, view, (.35, .58, .88) if ok else (.93, .50, .30)), (x, y + 24))
            D.text((x + 10, y + 2), lab, fill="#006c10" if ok else "#b02020", font=font)
    S.save(OUT / f"{n}_r{rep}.png"); print(n, flush=True)
