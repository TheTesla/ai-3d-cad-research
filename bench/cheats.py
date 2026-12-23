"""One-page API notes given to the model; same structure and similar length for every tool."""
COMMON = """You write one complete program for the CAD tool {tool} that builds the requested part.
Rules:
- Units are millimetres. Use exactly the coordinates and orientation given.
- Begin with exactly the given constants, one per line as NAME = value{semi}. Derive every dependent dimension, count and position from them, so that changing a constant rebuilds a correct part.
- Do not write files and do not read files; the harness exports the result.
- Answer with a single code block containing the whole program and nothing else.

{sheet}"""
SHEETS = {
"cadquery": ("CadQuery 2.8 (Python, OpenCASCADE B-rep)", """Notes on CadQuery:
import cadquery as cq, math (numpy is available). The final part must be assigned to the variable `result` (a Workplane or Shape with one solid).
- Primitives: cq.Workplane("XY").box(x,y,z,centered=(True,True,False)); .cylinder(height,radius,centered=...); .sphere(r); cq.Solid.makeCylinder(r,h,cq.Vector(p),cq.Vector(dir)); cq.Solid.makeCone(r1,r2,h).
- Booleans: a.union(b), a.cut(b), a.intersect(b). Transform: .translate((x,y,z)), .rotate((0,0,0),(0,0,1),deg).
- Sketch and extrude: .polyline(pts).close().extrude(h); .spline(pts,periodic=True).close() or .spline(pts).close(); .rect, .circle, .polygon(n,circumscribed_diameter); .pushPoints(pts); .workplane(offset=z).
- Extrude with twist: .twistExtrude(h,deg). Revolve: cq.Workplane("XZ").polyline(pts).close().revolve(360,(0,0,0),(0,1,0)) ("XZ" has local x=+X, local y=+Z, normal -Y).
- Loft: cq.Solid.makeLoft([wire1,wire2,...],ruled). Wires: cq.Wire.assembleEdges([...]), cq.Wire.makePolygon(points,close=True), cq.Edge.makeSpline([cq.Vector...],periodic=True).
- Sweep: cq.Workplane(plane).circle(r).sweep(path_workplane,isFrenet=True); helix: cq.Wire.makeHelix(pitch,height,radius).
- Fillet: .edges("|Z").fillet(r).
- Solid from facets: cq.Solid.makeSolid(cq.Shell.makeShell([cq.Face.makeFromWires(w) ...]))."""),
"build123d": ("build123d 0.15 (Python, OpenCASCADE B-rep)", """Notes on build123d (algebra mode):
from build123d import * ; import math (numpy is available). The final part must be assigned to the variable `result` (a Part/Solid/Compound with one solid).
- Primitives: Box(x,y,z), Cylinder(radius,height), Sphere(r), Cone(r1,r2,h), Torus(R,r); all centred on the origin by default; align=(Align.CENTER,Align.CENTER,Align.MIN) puts the bottom at z=0.
- Booleans: a + b, a - b, a & b. Placement: Pos(x,y,z) * obj, Rot(rx,ry,rz) * obj, Plane(origin=...,x_dir=...,z_dir=...) * obj, Locations / PolarLocations(r,n) * obj iterate.
- Sketch and extrude: extrude(make_face(Polyline(*pts,close=True)),amount=h); Rectangle, Circle, RegularPolygon(radius,n,major_radius=False), SlotCenterToCenter; Spline(*pts,periodic=True). extrude goes along the face normal.
- Revolve: revolve(Plane.XZ * make_face(Polyline(*pts,close=True)),axis=Axis.Z) (Plane.XZ has local x=+X, local y=+Z).
- Loft: loft([face1,face2,...],ruled=False) with faces placed by Pos(0,0,z) * face.
- Sweep: sweep(sections=plane * Circle(r),path=curve,is_frenet=True); Helix(pitch,height,radius); path ^ t gives a Location on a curve.
- Fillet: fillet(part.edges().filter_by(Axis.Z),radius=r).
- Solid from facets: Solid(Shell([Face(Wire.make_polygon(p)) ...]))."""),
"freecad": ("FreeCAD 1.1 (Python scripting of the Part module, OpenCASCADE B-rep)", """Notes on FreeCAD scripting:
import FreeCAD, Part, math; from FreeCAD import Vector, Rotation, Placement (numpy is available). The final part must be assigned to the variable `result` (a Part.Shape with one solid).
- Primitives: Part.makeBox(lx,ly,lz,Vector(corner)), Part.makeCylinder(r,h,Vector(base),Vector(dir)), Part.makeSphere(r,Vector(c)), Part.makeCone(r1,r2,h), Part.makeTorus(R,r).
- Booleans: a.fuse(b) or a.fuse([b,c]), a.cut(b), a.common(b); then .removeSplitter(). Transform in place: s.translate(Vector), s.rotate(Vector(0,0,0),Vector(0,0,1),deg); copy with s.copy().
- Profile and extrude: Part.Face(Part.makePolygon(closed_list_of_Vectors)).extrude(Vector(0,0,h)); curves: bs=Part.BSplineCurve(); bs.interpolate(pts,PeriodicFlag=True); Part.Wire([bs.toShape()]); Part.Circle(Vector(c),Vector(0,0,1),r).toShape().
- Revolve: face.revolve(Vector(0,0,0),Vector(0,0,1),360).
- Loft: Part.makeLoft([wire1,wire2,...],True,ruled) (solid=True).
- Sweep: Part.Wire(path_edges).makePipeShell([profile_wire],True,True) (solid, Frenet); helix: Part.makeHelix(pitch,height,radius).
- Fillet: shape.makeFillet(r,[edges]); select edges by geometry in a loop over shape.Edges.
- Solid from facets: Part.Solid(Part.Shell([Part.Face(Part.makePolygon(p)) ...]))."""),
"openscad": ("OpenSCAD (snapshot 2026.12, Manifold mesh backend)", """Notes on OpenSCAD:
The whole program is the part; top-level objects are fused implicitly. Put $fn=128; (or similar) after the constants for smooth circles. Angles are in degrees.
- Primitives: cube([x,y,z],center=false), cylinder(h=,r=/d=,r1=,r2=,center=), sphere(r=).
- Booleans: union(){}, difference(){first; rest are subtracted}, intersection(){}. Transform: translate([..]), rotate([rx,ry,rz]), rotate(a,v=[..]), mirror, hull(){}, minkowski(){}.
- Profile and extrude: linear_extrude(height=,twist=,slices=,scale=) polygon(points=[...]); circle(d=,$fn=6) gives a hexagon with corners on +X/-X; offset(r=).
- Positive twist in linear_extrude turns clockwise seen from +Z.
- Revolve: rotate_extrude() polygon([[r,z],...]) turns the (x,y) profile to (r,z) about Z.
- Lists: [for(i=[0:n-1]) expr]; functions: function f(x)=...; loops: for(i=[0:n-1]) ...; let(); concat(); norm(); cross().
- Loft, sweep and free surfaces have no command: build polyhedron(points=[...],faces=[...]) from generated points (faces clockwise seen from outside, closed surface), or hull() of consecutive thin sections / spheres.
- Use cutting bodies that extend past the surface (0.01 or more) to avoid coincident faces.
- Implicit surfaces have no command: approximate them with many small cubes or polyhedra (keep the number below about 100000)."""),
"solidcraft": ("SolidCraft 0.70 (parametric B-rep CAD, driven from Python)", """Notes on SolidCraft scripting:
A headless session is ready as the variable `d`; import math (numpy is available). Commands are d.cmd.<area>.<name>(keyword=...). The design must end with exactly one body, the part. Plain numbers are mm.
- Primitives: d.cmd.solid.box(length=x,width=y,height=z,corner=[..]) or center=[..]; d.cmd.solid.cylinder(diameter=|radius=,height=,base=[..],axis=[0,0,1]); d.cmd.solid.sphere(radius=,center=[..]); d.cmd.solid.cone(radius=,top_radius=,height=,base=[..]). All take operation="new"|"join"|"cut"|"intersect" (always pass it) and body_name="A" for new bodies.
- Booleans of bodies: d.cmd.solid.combine(target="A",tools=["B"],operation="join"|"cut"|"intersect"). Move: d.cmd.solid.move(bodies=["B"],axis=[0,0,1],angle="90 deg",origin=[0,0,0],translate=[..]).
- Sketch: s=d.cmd.sketch.create(plane="XY",offset=z)["sketch"], or plane={"origin":[..],"x_dir":[..],"y_dir":[..]} (normal = x_dir x y_dir; use this instead of "XZ"); draw d.cmd.sketch.line(points=[[x,y],...],closed=True), d.cmd.sketch.circle.center(center=[x,y],radius=r), d.cmd.sketch.spline.fit_point(points=[...],periodic=True) (closed smooth curve; do not repeat the first point); then d.cmd.sketch.finish().
- Extrude the last sketch: d.cmd.solid.extrude(distance=h,operation="new",body_name="A") along the sketch normal. A region inside another is a hole.
- Revolve: sketch in plane {"origin":[0,0,0],"x_dir":[1,0,0],"y_dir":[0,0,1]}, then d.cmd.solid.revolve(axis="Z",angle=360,operation="new").
- Loft: d.cmd.solid.loft(sections=[{"sketch":s1},{"sketch":s2},...],operation="new").
- Sweep a round tube: p=d.cmd.sketch.create3d()["sketch"]; c=d.cmd.sketch.spline3d.control_point(points=[[x,y,z],...])["curves"] (open cubic B-spline through the first and last control point only); d.cmd.sketch.finish(); d.cmd.solid.pipe(path_sketch=p,path=c,diameter=2*r,operation="new"); a path that closes on itself is refused: make two pipes that overlap a little and join them. Helical cut or ridge: d.cmd.solid.coil(diameter=,height=,pitch=,section="triangle",section_size=,base=[..],operation="cut"|"join").
- Fillet: d.cmd.solid.fillet(edges=[[x,y,z],...],radius=r), one point at the middle of each edge."""),
"xyzcadrs": ("xyzcadrs 0.4 with fuzzyometry (implicit CAD: a Python function of space)", """Notes on xyzcadrs:
The part is a numba function f(p) that returns 1 inside the material and 0 outside, where p[0],p[1],p[2] are x,y,z in mm. The harness meshes f with marching cubes and bisection onto the exact surface. Define exactly:
import math, numpy as np
from numba import njit
@njit
def f(p):
    x, y, z = p[0], p[1], p[2]
    ...
    return 1 if inside else 0
- Everything runs in numba nopython mode: use math functions, floats, plain loops, small tuples and if statements. Constants are global numbers. Helper functions need @njit too and must be defined before f.
- Booleans: `and`, `or`, `not` on conditions, or min (union), max (intersection), -d (complement) on signed distances d (negative inside).
- Transform a body by applying the inverse transform to the point. Repeat a feature by a loop, by abs() or by reducing the angle math.atan2(y,x) modulo the sector.
- The surface must be one connected surface; material must be bounded.
- fuzzyometry signed distances (all njit, negative inside): from fuzzyometry.bodies import fz_cuboid, fz_circle, fz_sphere: fz_cuboid((x,y,z),(lx,ly,lz),r) box centred on the origin with edge radius r; fz_circle((x,y),r) infinite cylinder; fz_sphere((x,y,z),r).
- from fuzzyometry.combinations import fz_and_chamfer, fz_or_chamfer: fz_and_chamfer(r,a,b,...) intersection and fz_or_chamfer(r,a,b,...) union with rounded transition r.
- Extrusion, revolution, loft, twist, sweep and lattice are written directly as formulas: conditions on z, on r=math.sqrt(x*x+y*y), on a cross-section whose size depends on z, on a rotated angle, on the distance to a sampled curve, or on a periodic function."""),
}
def system(tool):
    n, s = SHEETS[tool]
    return COMMON.format(tool=n, sheet=s, semi=";" if tool == "openscad" else "")
