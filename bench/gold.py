"""Pipeline control: the same hand-written flange in every tool must be graded as solved, before and after the edit."""
import sys, run_cad, grade
C="OD = 100\nT = 12\nHUB_D = 50\nHUB_H = 30\nBORE = 25\nN_HOLES = 6\nBC_D = 76\nHOLE_D = 9\n"
G={
"cadquery":"import cadquery as cq, math\n"+C+"""r=cq.Workplane("XY").circle(OD/2).extrude(T).union(cq.Workplane("XY").circle(HUB_D/2).extrude(HUB_H))
result=r.cut(cq.Workplane("XY").circle(BORE/2).extrude(HUB_H)).cut(cq.Workplane("XY").polarArray(BC_D/2,0,360,N_HOLES).circle(HOLE_D/2).extrude(T))""",
"build123d":"from build123d import *\n"+C+"""A=(Align.CENTER,Align.CENTER,Align.MIN)
result=Cylinder(OD/2,T,align=A)+Cylinder(HUB_D/2,HUB_H,align=A)-Cylinder(BORE/2,HUB_H,align=A)
for l in PolarLocations(BC_D/2,N_HOLES): result-=l*Cylinder(HOLE_D/2,T,align=A)""",
"freecad":"import Part,math\nfrom FreeCAD import Vector\n"+C+"""r=Part.makeCylinder(OD/2,T).fuse(Part.makeCylinder(HUB_D/2,HUB_H)).cut(Part.makeCylinder(BORE/2,HUB_H))
for i in range(N_HOLES):
    a=2*math.pi*i/N_HOLES; r=r.cut(Part.makeCylinder(HOLE_D/2,T,Vector(BC_D/2*math.cos(a),BC_D/2*math.sin(a),0)))
result=r""",
"openscad":C.replace("\n",";\n")+"""$fn=128;
difference(){union(){cylinder(d=OD,h=T);cylinder(d=HUB_D,h=HUB_H);}
translate([0,0,-1])cylinder(d=BORE,h=HUB_H+2);for(i=[0:N_HOLES-1])rotate(i*360/N_HOLES)translate([BC_D/2,0,-1])cylinder(d=HOLE_D,h=T+2);}""",
"solidcraft":"import math\n"+C+"""s=d.cmd.solid
s.cylinder(diameter=OD,height=T,operation="new",body_name="A"); s.cylinder(diameter=HUB_D,height=HUB_H,operation="join")
s.cylinder(diameter=BORE,height=HUB_H,operation="cut")
for i in range(N_HOLES):
    a=2*math.pi*i/N_HOLES; s.cylinder(diameter=HOLE_D,height=T,base=[BC_D/2*math.cos(a),BC_D/2*math.sin(a),0],operation="cut")""",
"xyzcadrs":"import math\nfrom numba import njit\n"+C+"""@njit
def f(p):
    x,y,z=p[0],p[1],p[2]; r=math.sqrt(x*x+y*y)
    if not ((r<=OD/2 and 0<=z<=T) or (r<=HUB_D/2 and 0<=z<=HUB_H)) or r<BORE/2: return 0
    for i in range(N_HOLES):
        a=2*math.pi*i/N_HOLES
        if (x-BC_D/2*math.cos(a))**2+(y-BC_D/2*math.sin(a))**2<HOLE_D**2/4: return 0
    return 1"""}
t=sys.argv[1]
for ed in (False,True):
    c=G[t]
    if ed: c=run_cad.set_param(c,"N_HOLES",8)
    r=run_cad.run(t,c,f"{run_cad.SP}/work/gold/{t}{int(ed)}",grade.size("flange"),60)
    g=grade.grade("flange",f"{run_cad.SP}/work/gold/{t}{int(ed)}/out.stl",ed) if r["ok"] else r["log"][-700:]
    print(t,"edit" if ed else "base",r["secs"],"step",r["step"],g)
