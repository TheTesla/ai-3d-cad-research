"""Plumbing check: the same two-part toy design in one tool must export two correct boxes. usage: asmplumb.py tool"""
import sys, asm, run_cad, grade; t = sys.argv[1]; asm.system(t)
C = {"cadquery": "import cadquery as cq\nparts={'a':cq.Workplane().box(10,10,10),'b':cq.Solid.makeCylinder(3,20,cq.Vector(20,0,0))}", "build123d": "from build123d import *\nparts={'a':Box(10,10,10),'b':Pos(20,0,10)*Cylinder(3,20)}",
"freecad": "import Part\nfrom FreeCAD import Vector\nparts={'a':Part.makeBox(10,10,10,Vector(-5,-5,-5)),'b':Part.makeCylinder(3,20,Vector(20,0,0))}", "openscad": "$fn=128;module a()cube(10,center=true);module b()translate([20,0,0])cylinder(r=3,h=20);if(PART==\"a\")a();if(PART==\"b\")b();",
"solidcraft": "d.cmd.solid.box(length=10,width=10,height=10,center=[0,0,0],operation='new',body_name='a');d.cmd.solid.cylinder(radius=3,height=20,base=[20,0,0],operation='new',body_name='b')",
"xyzcadrs": "from numba import njit\n@njit\ndef f_a(p):\n    return 1 if max(abs(p[0]),abs(p[1]),abs(p[2]))<5 else 0\n@njit\ndef f_b(p):\n    return 1 if (p[0]-20)**2+p[1]**2<9 and 0<p[2]<20 else 0"}[t]
wd = f"{run_cad.SP}/work/plumb/{t}"; r = asm.run(t, C, wd, "toy", dict(a=10, b=20))
for p in r["have"]: V, F = grade.load_stl(f"{wd}/{p}/out.stl"); print(t, p, V.min(0).round(2).tolist(), V.max(0).round(2).tolist())
print(t, "ok", r["ok"], "step", r["step"], "" if r["ok"] else r["log"][-500:], flush=True)
