"""Exploded contact sheets of the assemblies. usage: gallery_asm.py REP assembly... ; REP=0 writes only the large reference pictures"""
import sys; A = sys.argv[1:]; sys.argv = ["x", "0"]
import json, os, pathlib, numpy as np, vtk, gallery, grade, run_cad; from gallery import poly, TOOLS, MODELS, OUT, font, bold; from tasks_asm import ASM; from PIL import Image, ImageDraw; from vtk.util.numpy_support import vtk_to_numpy
rep = int(A[0]); W = 300
SHIFT = dict(helical_gearbox=dict(housing=-70, pinion=0, gear=0, key=0, shaft=42, cover=100), planetary=dict(ring=-32, sun=0, planet0=0, planet1=0, planet2=0, carrier=34), cycloidal=dict(housing=-34, camshaft=-4, disc1=12, disc2=26, output=48))
COL = [(.35, .58, .88), (.98, .76, .30), (.55, .75, .45), (.70, .55, .85), (.62, .66, .72), (.40, .75, .75)]
def shot(items, w, view=(.75, -1.3, .75)):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1); B = []
    for p, c, dz in items:
        cl = vtk.vtkCleanPolyData(); cl.SetInputData(p); n = vtk.vtkPolyDataNormals(); n.SetInputConnection(cl.GetOutputPort()); n.SetFeatureAngle(28); n.SplittingOn(); n.ConsistencyOff(); m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort()); m.ScalarVisibilityOff()
        a = vtk.vtkActor(); a.SetMapper(m); a.SetPosition(0, 0, dz); a.GetProperty().SetColor(*c); a.GetProperty().SetAmbient(.25); a.GetProperty().SetDiffuse(.8); r.AddActor(a); m.Update()
    g = vtk.vtkRenderWindow(); g.SetOffScreenRendering(1); g.SetMultiSamples(8); g.SetSize(w, w); g.AddRenderer(r); v = np.array(view); cam = r.GetActiveCamera(); cam.SetPosition(*v); cam.SetFocalPoint(0, 0, 0); cam.SetViewUp(0, 0, 1); cam.ParallelProjectionOn(); r.ResetCamera(); cam.Zoom(1.12); r.ResetCameraClippingRange(); g.Render()
    f = vtk.vtkWindowToImageFilter(); f.SetInput(g); f.ReadFrontBufferOff(); f.Update(); o = f.GetOutput(); d = o.GetDimensions(); return Image.fromarray(vtk_to_numpy(o.GetPointData().GetScalars()).reshape(d[1], d[0], -1)[::-1, :, :3].copy())
for n in A[1:]:
    parts = ASM[n]["parts"]; ref = [(gallery.refmesh(f"{n}.{p}"), COL[i % 6], SHIFT[n][p]) for i, p in enumerate(parts)]
    if rep == 0: shot(ref, 900).save(OUT / f"reference_{n}.png"); print(n); continue
    R = {}
    for m in MODELS:
        f = pathlib.Path(__file__).parent / f"results/{m}_asm{rep}.jsonl"
        for l in open(f) if f.exists() else []: r = json.loads(l); R[m, r["tool"], r["task"]] = r
    S = Image.new("RGB", (W * 7, 40 + 3 * (W + 40)), "white"); D = ImageDraw.Draw(S); S.paste(shot(ref, W), (0, 80)); D.text((10, 10), f"{n}: reference", fill="black", font=bold)
    for j, t in enumerate(TOOLS):
        D.text((W * (j + 1) + 10, 10), t, fill="black", font=bold)
        for i, m in enumerate(MODELS):
            r = R.get((m, t, n)); x, y = W * (j + 1), 40 + i * (W + 40)
            if not r: D.text((x + 10, y), f"{m}: pending", fill="#888", font=font); continue
            g = r["final"]; ok = g["solved"]; L = r["rounds"][-1]; wd = f"{run_cad.SP}/work/{m}_asm{rep}/{t}/{n}/{len(r['rounds']) - 1}"; it = []
            for k, p in enumerate(parts):
                q = f"{wd}/{p}/{'step' if g['parts'][p].get('via') == 'step' else 'out'}.stl"
                if p in L["have"] and os.path.exists(q): it.append((poly(*grade.load_stl(q)), COL[k % 6] if g["parts"][p]["solved"] else (.88, .25, .18), SHIFT[n][p]))
            if it: S.paste(shot(it, W), (x, y + 38))
            D.text((x + 10, y), f"{m}: " + ("OK" if ok else "FAIL") + f"  parts {g['n_ok']}/{g['n']}" + ("  edit " + ("OK" if r["edit"]["solved"] else "FAIL") if ok else ""), fill="#006c10" if ok else "#b02020", font=font)
            bad = [p for p in parts if not g["parts"][p]["solved"]]; D.text((x + 10, y + 18), ("wrong: " + ", ".join(bad) if bad else "") + ("  collision" if max(g["interference"].values(), default=0) > .005 else ""), fill="#b02020", font=font)
    S.save(OUT / f"{n}_r{rep}.png"); print(n, flush=True)
