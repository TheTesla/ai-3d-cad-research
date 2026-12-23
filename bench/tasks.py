"""CADFuncBench-18: 18 text-to-CAD tasks in six application domains.

The ground truth of every task is an occupancy function occ(P, X) -> bool on
points X (N x 3, millimetres). It uses no CAD kernel and no mesh, so it does not
favour any of the compared tools' geometry representations.

Every task has
  params : named constants the generated program must define and derive from
  edit   : one parameter change, applied by the grader to the *program text*
  loose  : box that surely contains the part (for sampling), as f(P)
  feats  : small boxes around features that global IoU would dilute, as f(P)
"""
import numpy as np

pi = np.pi
TASKS = {}


def task(name, domain, params, edit, loose, feats, spec):
    def deco(f):
        TASKS[name] = dict(name=name, domain=domain, params=params, edit=edit, loose=loose,
                           feats=feats, spec=" ".join(spec.split()), occ=f)
        return f
    return deco


def cyl(x, y, r, cx=0.0, cy=0.0):
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def hexa(x, y, af):
    """hexagon, across-flats af, two flats perpendicular to X"""
    h = af / 2
    return (np.abs(x) <= h) & (np.abs(x / 2 + y * 3 ** .5 / 2) <= h) & (np.abs(x / 2 - y * 3 ** .5 / 2) <= h)


def box(cx, cy, cz, sx, sy, sz):
    return ((cx - sx / 2, cy - sy / 2, cz - sz / 2), (cx + sx / 2, cy + sy / 2, cz + sz / 2))


# ------------------------------------------------------------------ machines
@task("flange", "machines", dict(OD=100, T=12, HUB_D=50, HUB_H=30, BORE=25, N_HOLES=6, BC_D=76, HOLE_D=9),
      ("N_HOLES", 8), lambda P: ((-55, -55, -2), (55, 55, 35)),
      lambda P: [box(38 * np.cos(a), 38 * np.sin(a), 6, 12, 12, 11) for a in 2 * pi * np.arange(P["N_HOLES"]) / P["N_HOLES"]] + [box(0, 0, 20, 30, 30, 12)],
      """Pipe flange, axis = Z axis. A disc of diameter OD from z=0 to z=T, plus a coaxial hub cylinder of
      diameter HUB_D from z=0 to z=HUB_H. A coaxial through bore of diameter BORE. N_HOLES through holes of
      diameter HOLE_D parallel to Z, equally spaced on a bolt circle of diameter BC_D, the first hole centred on the +X axis.""")
def _(P, X):
    x, y, z = X.T
    s = (cyl(x, y, P["OD"] / 2) & (z >= 0) & (z <= P["T"])) | (cyl(x, y, P["HUB_D"] / 2) & (z >= 0) & (z <= P["HUB_H"]))
    s &= ~cyl(x, y, P["BORE"] / 2)
    for a in 2 * pi * np.arange(P["N_HOLES"]) / P["N_HOLES"]:
        s &= ~cyl(x, y, P["HOLE_D"] / 2, P["BC_D"] / 2 * np.cos(a), P["BC_D"] / 2 * np.sin(a))
    return s


@task("gear", "machines", dict(MODULE=2, Z=20, THICK=10, BORE=8), ("Z", 27),
      lambda P: ((-P["MODULE"] * (P["Z"] + 3) / 2, -P["MODULE"] * (P["Z"] + 3) / 2, -1), (P["MODULE"] * (P["Z"] + 3) / 2, P["MODULE"] * (P["Z"] + 3) / 2, 11)),
      lambda P: [box(P["MODULE"] * P["Z"] / 2 * np.cos(a), P["MODULE"] * P["Z"] / 2 * np.sin(a), 5, 4, 4, 9) for a in 2 * pi / P["Z"] * np.array([0, .5, 3, 7.5])],
      """Involute spur gear, axis = Z axis, from z=0 to z=THICK, module MODULE, Z teeth, pressure angle 20 degrees, no profile
      shift, no backlash. Pitch radius rp=MODULE*Z/2, base radius rb=rp*cos(20deg), tip radius rp+MODULE, root radius rp-1.25*MODULE.
      Tooth flanks are true involutes of the base circle; tooth thickness at the pitch circle is half the circular pitch.
      Below the base circle the flanks continue as radial straight lines down to the root circle (no root fillet).
      One tooth is centred on the +X axis. Coaxial through bore of diameter BORE.""")
def _(P, X):
    x, y, z = X.T
    m, n = P["MODULE"], P["Z"]
    r, th = np.hypot(x, y), np.arctan2(y, x)
    rp = m * n / 2
    rb = rp * np.cos(np.radians(20))
    inv = lambda a: np.tan(a) - a
    al = np.arccos(np.clip(rb / np.maximum(r, 1e-9), 0, 1))
    half = pi / (2 * n) + inv(np.radians(20)) - inv(np.where(r > rb, al, 0.0))
    t = (th + pi / n) % (2 * pi / n) - pi / n
    return (z >= 0) & (z <= P["THICK"]) & (r >= P["BORE"] / 2) & ((r <= rp - 1.25 * m) | ((r <= rp + m) & (np.abs(t) <= half)))


@task("bolt", "machines", dict(MAJOR_D=10, PITCH=2, DEPTH=1.2, LENGTH=30, HEAD_AF=16, HEAD_H=8), ("PITCH", 3),
      lambda P: ((-10, -10, -9), (10, 10, 32)),
      lambda P: [box(4.4, 0, 15, 1.6, 3, 16), box(-4.4, 0, 15, 1.6, 3, 16), box(0, 4.4, 15, 3, 1.6, 16)],
      """Hexagon-head bolt with a real modelled external thread, axis = Z axis. Hexagonal head from z=-HEAD_H to z=0,
      width across flats HEAD_AF, two of the flats perpendicular to the X axis. Threaded shank from z=0 to z=LENGTH, cut off
      flat at both ends. Right-handed single-start symmetric V thread with sharp crests and roots: at height z and polar angle
      a (radians, atan2(y,x)) the shank surface radius is MAJOR_D/2 - DEPTH*(1 - w), with w = abs(2*frac(z/PITCH - a/(2*pi)) - 1),
      frac(u)=u-floor(u). So a crest (radius MAJOR_D/2) lies on the +X side at z=0, PITCH, 2*PITCH, ...""")
def _(P, X):
    x, y, z = X.T
    u = z / P["PITCH"] - np.arctan2(y, x) / (2 * pi)
    w = np.abs(2 * (u - np.floor(u)) - 1)
    sh = (z >= 0) & (z <= P["LENGTH"]) & (np.hypot(x, y) <= P["MAJOR_D"] / 2 - P["DEPTH"] * (1 - w))
    return sh | ((z >= -P["HEAD_H"]) & (z <= 0) & hexa(x, y, P["HEAD_AF"]))


# ------------------------------------------------------------------ tools
@task("wrench", "tools", dict(HEAD_D=40, JAW=17, JAW_X=6, HANDLE_W=18, HANDLE_L=120, T=6, HANG_D=8), ("JAW", 13),
      lambda P: ((-22, -22, -1), (132, 22, 7)),
      lambda P: [box(-8, P["JAW"] / 2, 3, 12, 4, 5), box(6, 0, 3, 5, 10, 5), box(120, 0, 3, 11, 11, 5)],
      """Flat open-ended wrench, extruded from z=0 to z=T. Head: disc of diameter HEAD_D centred on the origin. Handle: rectangle
      from x=0 to x=HANDLE_L, width HANDLE_W centred on y=0, ending in a full semicircle of diameter HANDLE_W centred at
      (HANDLE_L,0). Jaw opening: everything with x <= JAW_X and |y| <= JAW/2 is removed (a slot open towards -X with a flat
      bottom at x=JAW_X). Hanging hole of diameter HANG_D through the handle at (HANDLE_L,0).""")
def _(P, X):
    x, y, z = X.T
    w = P["HANDLE_W"] / 2
    s = cyl(x, y, P["HEAD_D"] / 2) | ((x >= 0) & (x <= P["HANDLE_L"]) & (np.abs(y) <= w)) | cyl(x, y, w, P["HANDLE_L"])
    return s & ~((x <= P["JAW_X"]) & (np.abs(y) <= P["JAW"] / 2)) & ~cyl(x, y, P["HANG_D"] / 2, P["HANDLE_L"]) & (z >= 0) & (z <= P["T"])


@task("knob", "tools", dict(R=20, AMP=1.5, N_LOBES=8, H=20, NUT_AF=13, NUT_H=8, HOLE_D=8.4), ("N_LOBES", 11),
      lambda P: ((-23, -23, -1), (23, 23, 21)),
      lambda P: [box(20, 0, 10, 4, 6, 18), box(-20, 0, 10, 4, 6, 18), box(0, 0, 4, 16, 17, 7), box(0, 0, 14, 12, 12, 9)],
      """Clamping knob, axis = Z axis, from z=0 to z=H. The outer cross-section is the smooth closed curve given in polar
      coordinates by radius(a) = R + AMP*cos(N_LOBES*a). From the bottom (z=0 up to z=NUT_H) a hexagonal nut pocket, width across
      flats NUT_AF, two flats perpendicular to the X axis. A coaxial through hole of diameter HOLE_D.""")
def _(P, X):
    x, y, z = X.T
    s = (np.hypot(x, y) <= P["R"] + P["AMP"] * np.cos(P["N_LOBES"] * np.arctan2(y, x))) & (z >= 0) & (z <= P["H"])
    return s & ~cyl(x, y, P["HOLE_D"] / 2) & ~(hexa(x, y, P["NUT_AF"]) & (z <= P["NUT_H"]))


@task("vise_jaw", "tools", dict(L=80, W=16, H=30, V_DEPTH=6, H_DEPTH=4, HOLE_X=28, HOLE_D=5.5, CB_D=10, CB_DEPTH=6), ("V_DEPTH", 9),
      lambda P: ((-42, -1, -1), (42, 17, 31)),
      lambda P: [box(0, P["V_DEPTH"] / 2, 6, 2 * P["V_DEPTH"], P["V_DEPTH"], 10), box(17, 2, 15, 8, 4, 8), box(28, 8, 15, 11, 15, 11), box(-28, 8, 15, 11, 15, 11)],
      """Vise jaw insert: block -L/2<=x<=L/2, 0<=y<=W, 0<=z<=H. The clamping face is y=0. Two 90-degree V-grooves are cut into
      it: a vertical groove (parallel to Z, full height) centred at x=0 with depth V_DEPTH, i.e. removing y < V_DEPTH-|x|; and a
      horizontal groove (parallel to X, full length) centred at z=H/2 with depth H_DEPTH, i.e. removing y < H_DEPTH-|z-H/2|.
      Two mounting holes parallel to Y at x=-HOLE_X and x=+HOLE_X, z=H/2: through diameter HOLE_D, counterbore diameter CB_D
      from the clamping face y=0 to y=CB_DEPTH.""")
def _(P, X):
    x, y, z = X.T
    zc = z - P["H"] / 2
    s = (np.abs(x) <= P["L"] / 2) & (y >= 0) & (y <= P["W"]) & (z >= 0) & (z <= P["H"])
    s &= ~(y < P["V_DEPTH"] - np.abs(x)) & ~(y < P["H_DEPTH"] - np.abs(zc))
    for c in (-P["HOLE_X"], P["HOLE_X"]):
        s &= ~cyl(x, zc, P["HOLE_D"] / 2, c) & ~(cyl(x, zc, P["CB_D"] / 2, c) & (y <= P["CB_DEPTH"]))
    return s


# ------------------------------------------------------------------ furniture
@task("table", "furniture", dict(LENGTH=600, WIDTH=400, HEIGHT=400, TOP_T=20, CORNER_R=40, LEG=40, INSET=30, APRON_T=20, APRON_H=60), ("LENGTH", 900),
      lambda P: ((-P["LENGTH"] / 2 - 10, -210, -10), (P["LENGTH"] / 2 + 10, 210, 410)),
      lambda P: [box(P["LENGTH"] / 2 - 20, 180, 390, 40, 40, 18), box(P["LENGTH"] / 2 - 50, -150, 150, 60, 60, 280), box(0, 150, 350, 100, 40, 80), box(P["LENGTH"] / 2 - 50, 0, 350, 40, 100, 80)],
      """Coffee table centred on the Z axis, floor at z=0. Top: LENGTH (x) by WIDTH (y), from z=HEIGHT-TOP_T to z=HEIGHT, its four
      vertical corners rounded with radius CORNER_R. Four square legs LEG x LEG from z=0 to z=HEIGHT-TOP_T; the outer faces of the
      legs are INSET inside the outer edges of the top (in x and in y). Four aprons, each APRON_T thick and APRON_H high, directly
      below the top (upper edge at z=HEIGHT-TOP_T), connecting neighbouring legs, centred on the leg centre lines. One fused solid.""")
def _(P, X):
    x, y, z = np.abs(X[:, 0]), np.abs(X[:, 1]), X[:, 2]
    a, b, r, h = P["LENGTH"] / 2, P["WIDTH"] / 2, P["CORNER_R"], P["HEIGHT"] - P["TOP_T"]
    top = (x <= a) & (y <= b) & ~((x > a - r) & (y > b - r) & ((x - a + r) ** 2 + (y - b + r) ** 2 > r * r)) & (z >= h) & (z <= P["HEIGHT"])
    cx, cy, l, t = a - P["INSET"] - P["LEG"] / 2, b - P["INSET"] - P["LEG"] / 2, P["LEG"] / 2, P["APRON_T"] / 2
    leg = (np.abs(x - cx) <= l) & (np.abs(y - cy) <= l) & (z >= 0) & (z <= h)
    ap = (((np.abs(y - cy) <= t) & (x <= cx)) | ((np.abs(x - cx) <= t) & (y <= cy))) & (z >= h - P["APRON_H"]) & (z <= h)
    return top | leg | ap


@task("shelf", "furniture", dict(W=800, D=300, H=1200, T=18, BACK_T=6, N_SHELVES=3), ("N_SHELVES", 5),
      lambda P: ((-10, -10, -10), (810, 310, 1210)),
      lambda P: [box(400, 150, P["T"] + (i + 1) * (P["H"] - 2 * P["T"] - P["N_SHELVES"] * P["T"]) / (P["N_SHELVES"] + 1) + (i + .5) * P["T"], 100, 100, 60) for i in range(P["N_SHELVES"])] + [box(400, 297, 100, 100, 20, 80), box(9, 100, 100, 40, 100, 80)],
      """Open bookshelf, occupying 0<=x<=W, 0<=y<=D, 0<=z<=H, all boards T thick. Two full-height side boards (at x=0..T and
      x=W-T..W), a bottom board (z=0..T) and a top board (z=H-T..H) spanning between them over the full depth, and N_SHELVES inner
      shelves (full depth) placed so that the N_SHELVES+1 clear openings between bottom board, shelves and top board all have equal
      height. A back panel BACK_T thick at y=D-BACK_T..D covers the whole back. The front (y=0) is open. One fused solid.""")
def _(P, X):
    x, y, z = X.T
    W, D, H, T, n = P["W"], P["D"], P["H"], P["T"], P["N_SHELVES"]
    inb = (x >= 0) & (x <= W) & (y >= 0) & (y <= D) & (z >= 0) & (z <= H)
    gap = (H - 2 * T - n * T) / (n + 1)
    s = (x <= T) | (x >= W - T) | (z <= T) | (z >= H - T) | (y >= D - P["BACK_T"])
    for i in range(n):
        z0 = T + (i + 1) * gap + i * T
        s |= (z >= z0) & (z <= z0 + T)
    return inb & s


@task("stool", "furniture", dict(SEAT_D=320, SEAT_T=30, HEIGHT=450, LEG_D=36, R_TOP=90, R_BOTTOM=170), ("R_BOTTOM", 210),
      lambda P: ((-250, -250, -5), (250, 250, 455)),
      lambda P: [box(P["R_BOTTOM"] * np.cos(a), P["R_BOTTOM"] * np.sin(a), 20, 60, 60, 38) for a in (0, 2 * pi / 3, 4 * pi / 3)] + [box(0, 0, 435, 60, 60, 60)],
      """Three-legged stool, floor at z=0. Seat: disc of diameter SEAT_D from z=HEIGHT-SEAT_T to z=HEIGHT, axis = Z axis. Three
      splayed round legs of diameter LEG_D at azimuth angles 0, 120 and 240 degrees: the leg axis at azimuth 0 is the straight line
      through (R_TOP,0,HEIGHT-SEAT_T) and (R_BOTTOM,0,0); the others are rotated copies about Z. Each leg is that infinite cylinder
      clipped to 0<=z<=HEIGHT-SEAT_T/2, so the feet are cut flat on the floor and the upper ends are buried in the seat. One fused solid.""")
def _(P, X):
    x, y, z = X.T
    h = P["HEIGHT"] - P["SEAT_T"]
    s = cyl(x, y, P["SEAT_D"] / 2) & (z >= h) & (z <= P["HEIGHT"])
    for a in (0, 2 * pi / 3, 4 * pi / 3):
        c = np.array([np.cos(a), np.sin(a), 0])
        p0, p1 = c * P["R_BOTTOM"], c * P["R_TOP"] + [0, 0, h]
        u = (p1 - p0) / np.linalg.norm(p1 - p0)
        d = np.linalg.norm(np.cross(X - p0, u), axis=1)
        s |= (d <= P["LEG_D"] / 2) & (z >= 0) & (z <= P["HEIGHT"] - P["SEAT_T"] / 2)
    return s


# ------------------------------------------------------------------ toys
@task("brick", "toys", dict(NX=4, NY=2, PITCH=8, GAP=0.2, H=9.6, STUD_D=4.8, STUD_H=1.8, WALL=1.5, ROOF=1.0, TUBE_OD=6.5, TUBE_ID=4.8), ("NX", 6),
      lambda P: ((-P["NX"] * 4 - 1, -9, -1), (P["NX"] * 4 + 1, 9, 12)),
      lambda P: [box((i - (P["NX"] - 1) / 2) * 8, 4, 10.5, 6, 6, 1.7) for i in range(P["NX"])] + [box((i - (P["NX"] - 2) / 2) * 8, 0, 4, 7, 7, 7) for i in range(P["NX"] - 1)],
      """Toy building brick with NX by NY studs, centred on the Z axis. Body: (NX*PITCH-GAP) in x by (NY*PITCH-GAP) in y, z=0 to z=H.
      It is hollow from below: outer walls WALL thick, roof ROOF thick (cavity from z=0 to z=H-ROOF). NX*NY solid cylindrical
      studs of diameter STUD_D and height STUD_H on top, in a grid with spacing PITCH centred on the brick. Inside the cavity, tubes
      with outer diameter TUBE_OD and inner diameter TUBE_ID run from z=0 to the roof, centred between every group of four studs, i.e.
      (NX-1)*(NY-1) tubes in a grid with spacing PITCH. The tube bores are open at the bottom and closed by the roof.""")
def _(P, X):
    x, y, z = X.T
    a, b, w, p = (P["NX"] * P["PITCH"] - P["GAP"]) / 2, (P["NY"] * P["PITCH"] - P["GAP"]) / 2, P["WALL"], P["PITCH"]
    s = (np.abs(x) <= a) & (np.abs(y) <= b) & (z >= 0) & (z <= P["H"])
    s &= ~((np.abs(x) < a - w) & (np.abs(y) < b - w) & (z < P["H"] - P["ROOF"]))
    for i in range(P["NX"]):
        for j in range(P["NY"]):
            s |= cyl(x, y, P["STUD_D"] / 2, (i - (P["NX"] - 1) / 2) * p, (j - (P["NY"] - 1) / 2) * p) & (z >= 0 + P["H"]) & (z <= P["H"] + P["STUD_H"])
    for i in range(P["NX"] - 1):
        for j in range(P["NY"] - 1):
            c = ((i - (P["NX"] - 2) / 2) * p, (j - (P["NY"] - 2) / 2) * p)
            s |= cyl(x, y, P["TUBE_OD"] / 2, *c) & ~cyl(x, y, P["TUBE_ID"] / 2, *c) & (z >= 0) & (z <= P["H"] - P["ROOF"])
    return s


@task("top", "toys", dict(R_MAX=28, R_NECK=5, R_STEM=4, Z_RIM=22, H=60), ("R_MAX", 36),
      lambda P: ((-38, -38, -1), (38, 38, 61)),
      lambda P: [box(0, 0, 3, 8, 8, 6), box(0, 0, 45, 10, 10, 28), box(P["R_MAX"] - 3, 0, 25, 6, 6, 8)],
      """Spinning top: solid of revolution about the Z axis. The half-profile in the (r,z) half-plane is the closed polygon with
      straight edges through (0,0), (4,6), (R_MAX,Z_RIM), (R_MAX,Z_RIM+6), (R_NECK,Z_RIM+12), (R_STEM,H), (0,H).""")
def _(P, X):
    x, y, z = X.T
    zs = [0, 6, P["Z_RIM"], P["Z_RIM"] + 6, P["Z_RIM"] + 12, P["H"]]
    rs = [0, 4, P["R_MAX"], P["R_MAX"], P["R_NECK"], P["R_STEM"]]
    return (z >= 0) & (z <= P["H"]) & (np.hypot(x, y) <= np.interp(z, zs, rs))


PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (-1, 1), (1, -1), (1, 1)],
        5: [(-1, -1), (-1, 1), (1, -1), (1, 1), (0, 0)], 6: [(-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 0), (1, 1)]}


def _pips(P):
    h, o = P["SIZE"] / 2, P["PIP_OFFSET"]
    F = {1: lambda a, b: (a, b, h), 6: lambda a, b: (a, b, -h), 2: lambda a, b: (h, a, b), 5: lambda a, b: (-h, a, b), 3: lambda a, b: (a, h, b), 4: lambda a, b: (a, -h, b)}
    return [F[n](a * o, b * o) for n in F for a, b in PIPS[n]]


def _pipbox(P, p):
    h, p = P["SIZE"] / 2, np.array(p, float)
    return tuple(np.clip(p - 1.6, -h, h - 1.6)), tuple(np.clip(p + 1.6, -h + 1.6, h))


@task("dice", "toys", dict(SIZE=20, EDGE_R=3, PIP_R=1.8, PIP_OFFSET=5), ("SIZE", 26),
      lambda P: ((-14, -14, -14), (14, 14, 14)),
      lambda P: [_pipbox(P, p) for p in _pips(P)] + [box(P["SIZE"] / 2 - 1, P["SIZE"] / 2 - 1, P["SIZE"] / 2 - 1, 2, 2, 2)],
      """Playing die: cube of edge length SIZE centred on the origin, all twelve edges rounded with radius EDGE_R (corners become
      sphere octants of radius EDGE_R). Pips are spherical dimples: a sphere of radius PIP_R centred exactly on the flat face plane is
      subtracted. With o=PIP_OFFSET and h=SIZE/2 the pip centres are: face z=+h (1 pip): (0,0,h). Face z=-h (6): (x,y,-h) for x in
      {-o,o}, y in {-o,0,o}. Face x=+h (2): (h,-o,-o),(h,o,o). Face x=-h (5): (-h,0,0) and (-h,±o,±o) all four sign combinations.
      Face y=+h (3): (-o,h,-o),(0,h,0),(o,h,o). Face y=-h (4): (±o,-h,±o) all four sign combinations.""")
def _(P, X):
    h, r = P["SIZE"] / 2, P["EDGE_R"]
    q = np.maximum(np.abs(X) - (h - r), 0)
    s = np.linalg.norm(q, axis=1) <= r
    for p in _pips(P):
        s &= np.linalg.norm(X - p, axis=1) > P["PIP_R"]
    return s


# ------------------------------------------------------------------ art
@task("vase", "art", dict(R0=30, BULGE=10, H=120, LOBES=6, LOBE_DEPTH=0.15, TWIST_DEG=60, WALL=3, FLOOR=4), ("TWIST_DEG", 120),
      lambda P: ((-50, -50, -2), (50, 50, 122)),
      lambda P: [box(0, 0, 4, 30, 30, 6), box(40, 0, 45, 16, 30, 10), box(0, 40, 75, 30, 16, 10), box(-36, 0, 100, 16, 30, 10)],
      """Twisted lobed vase, axis = Z axis, z=0 to z=H, open at the top. At height z the outer cross-section is, in polar
      coordinates, radius(a,z) = (R0 + BULGE*sin(pi*z/H)) * (1 + LOBE_DEPTH*cos(LOBES*(a - t(z)))), with twist t(z) = TWIST_DEG*z/H
      (degrees, counter-clockwise seen from +Z with increasing z). The interior is hollow: for z > FLOOR everything with polar radius
      less than radius(a,z) - WALL is removed (radial wall thickness WALL). Below z=FLOOR the vase is solid.""")
def _(P, X):
    x, y, z = X.T
    a, r = np.arctan2(y, x), np.hypot(x, y)
    R = (P["R0"] + P["BULGE"] * np.sin(pi * z / P["H"])) * (1 + P["LOBE_DEPTH"] * np.cos(P["LOBES"] * (a - np.radians(P["TWIST_DEG"]) * z / P["H"])))
    return (z >= 0) & (z <= P["H"]) & (r <= R) & ((z <= P["FLOOR"]) | (r >= R - P["WALL"]))


@task("gyroid", "art", dict(R=30, CELL=20, LEVEL=0.5), ("CELL", 15),
      lambda P: ((-31, -31, -31), (31, 31, 31)),
      lambda P: [box(0, 0, 0, 20, 20, 20), box(15, 10, 5, 15, 15, 15)],
      """Gyroid sphere sculpture: the part of the solid sphere of radius R centred on the origin where abs(g) <= LEVEL, with
      g = sin(k*x)*cos(k*y) + sin(k*y)*cos(k*z) + sin(k*z)*cos(k*x) and k = 2*pi/CELL.""")
def _(P, X):
    k = 2 * pi / P["CELL"]
    s, c = np.sin(k * X), np.cos(k * X)
    return (np.linalg.norm(X, axis=1) <= P["R"]) & (np.abs(s[:, 0] * c[:, 1] + s[:, 1] * c[:, 2] + s[:, 2] * c[:, 0]) <= P["LEVEL"])


@task("trefoil", "art", dict(S=10, TUBE_R=4), ("TUBE_R", 5),
      lambda P: ((-36, -36, -16), (36, 36, 16)),
      lambda P: [box(*(10 * np.array([np.sin(t) + 2 * np.sin(2 * t), np.cos(t) - 2 * np.cos(2 * t), -np.sin(3 * t)])), 14, 14, 14) for t in (0.3, 2.0, 4.1)],
      """Trefoil knot sculpture: a round tube of radius TUBE_R (all points within distance TUBE_R of the centre curve) along the closed
      curve x = S*(sin(t)+2*sin(2t)), y = S*(cos(t)-2*cos(2t)), z = -S*sin(3t), t from 0 to 2*pi.""")
def _(P, X):
    from scipy.spatial import cKDTree
    t = np.linspace(0, 2 * pi, 6000, endpoint=False)
    C = P["S"] * np.c_[np.sin(t) + 2 * np.sin(2 * t), np.cos(t) - 2 * np.cos(2 * t), -np.sin(3 * t)]
    return cKDTree(C).query(X, distance_upper_bound=P["TUBE_R"] + 1)[0] <= P["TUBE_R"]


# ------------------------------------------------------------------ vehicles
@task("rim", "vehicles", dict(OD=200, ID=170, RIM_W=60, HUB_D=60, HUB_W=30, BORE=20, N_SPOKES=5, SPOKE_W=24, SPOKE_T=16, LUG_R=20, LUG_D=8), ("N_SPOKES", 7),
      lambda P: ((-102, -102, -32), (102, 102, 32)),
      lambda P: [box(58 * np.cos(a), 58 * np.sin(a), 0, 34, 34, 20) for a in 2 * pi * np.arange(P["N_SPOKES"]) / P["N_SPOKES"]] + [box(20 * np.cos(a), 20 * np.sin(a), 0, 10, 10, 28) for a in 2 * pi * (np.arange(P["N_SPOKES"]) + .5) / P["N_SPOKES"]],
      """Vehicle wheel rim, axis = Z axis, symmetric about z=0. Outer ring: outer diameter OD, inner diameter ID, width RIM_W
      (|z|<=RIM_W/2). Hub: cylinder of diameter HUB_D, width HUB_W. N_SPOKES equally spaced straight spokes of rectangular
      cross-section, SPOKE_W wide (tangential) and SPOKE_T thick (|z|<=SPOKE_T/2), running radially from the hub into the ring without
      protruding outside the ring; the first spoke points along +X. Coaxial through bore of diameter BORE in the hub. N_SPOKES lug holes of
      diameter LUG_D parallel to Z through the hub, on a circle of radius LUG_R, each halfway between two spokes (first at angle
      180/N_SPOKES degrees). One fused solid.""")
def _(P, X):
    x, y, z = X.T
    r, n = np.hypot(x, y), P["N_SPOKES"]
    s = ((r <= P["OD"] / 2) & (r >= P["ID"] / 2) & (np.abs(z) <= P["RIM_W"] / 2)) | ((r <= P["HUB_D"] / 2) & (np.abs(z) <= P["HUB_W"] / 2))
    for a in 2 * pi * np.arange(n) / n:
        s |= (x * np.cos(a) + y * np.sin(a) >= 0) & (np.abs(-x * np.sin(a) + y * np.cos(a)) <= P["SPOKE_W"] / 2) & (np.abs(z) <= P["SPOKE_T"] / 2) & (r <= (P["OD"] + P["ID"]) / 4)
    s &= r >= P["BORE"] / 2
    for a in 2 * pi * (np.arange(n) + .5) / n:
        s &= ~cyl(x, y, P["LUG_D"] / 2, P["LUG_R"] * np.cos(a), P["LUG_R"] * np.sin(a))
    return s


@task("wing", "vehicles", dict(ROOT_CHORD=120, TIP_CHORD=60, SPAN=200, SWEEP=40, TT=0.12), ("TIP_CHORD", 90),
      lambda P: ((-2, -2, -9), (135, 202, 9)),
      lambda P: [box(15, 20, 0, 20, 20, 16), box(37 + P["TIP_CHORD"] * .3, 185, 0, 30, 20, 10), box(P["ROOT_CHORD"] * .8, 30, 0, 30, 20, 8)],
      """Tapered swept wing panel. Span along +Y from y=0 (root) to y=SPAN (tip), chord along +X, thickness along Z, symmetric about
      z=0. At span station f=y/SPAN the local chord is c = ROOT_CHORD + f*(TIP_CHORD-ROOT_CHORD) and the leading edge is at x = SWEEP*f.
      The section is a symmetric NACA 4-digit profile with closed trailing edge: with s=(x-SWEEP*f)/c in [0,1], the half thickness is
      5*TT*c*(0.2969*sqrt(s) - 0.1260*s - 0.3516*s^2 + 0.2843*s^3 - 0.1036*s^4). Straight (ruled) surface between root and tip, solid.""")
def _(P, X):
    x, y, z = X.T
    f = y / P["SPAN"]
    c = P["ROOT_CHORD"] + f * (P["TIP_CHORD"] - P["ROOT_CHORD"])
    s = (x - P["SWEEP"] * f) / c
    q = np.clip(s, 0, 1)
    h = 5 * P["TT"] * c * (.2969 * np.sqrt(q) - .1260 * q - .3516 * q ** 2 + .2843 * q ** 3 - .1036 * q ** 4)
    return (f >= 0) & (f <= 1) & (s >= 0) & (s <= 1) & (np.abs(z) <= h)


@task("drone_arm", "vehicles", dict(MOUNT_D=34, MOUNT_H=5, SHAFT_D=8, BC_D=19, SCREW_D=3.2, ARM_L=130, ARM_W=14, ARM_H=10, WALL=2), ("ARM_L", 170),
      lambda P: ((-18, -18, -1), (P["ARM_L"] + 1, 18, 11)),
      lambda P: [box(6.72 * i, 6.72 * j, 2.5, 5, 5, 4.6) for i in (-1, 1) for j in (-1, 1)] + [box(P["ARM_L"] - 20, 0, 5, 30, 13.8, 9.8), box(20, 0, 5, 8, 9, 5), box(0, 0, 2.5, 10, 10, 4.6)],
      """Multicopter arm with motor mount. Mount: disc of diameter MOUNT_D centred on the Z axis, z=0 to z=MOUNT_H, with a central through
      hole of diameter SHAFT_D and four through holes of diameter SCREW_D on a bolt circle of diameter BC_D at 45, 135, 225 and 315
      degrees. Arm: rectangular tube along +X from x=12 to x=ARM_L, width ARM_W centred on y=0, z=0 to z=ARM_H, wall thickness
      WALL on all four sides. Its rectangular channel starts at x=20 (solid before that) and is open at the end x=ARM_L.
      The arm is fused with the disc; the holes do not touch the arm.""")
def _(P, X):
    x, y, z = X.T
    s = cyl(x, y, P["MOUNT_D"] / 2) & (z >= 0) & (z <= P["MOUNT_H"]) & ~cyl(x, y, P["SHAFT_D"] / 2)
    for a in pi / 4 * np.array([1, 3, 5, 7]):
        s &= ~cyl(x, y, P["SCREW_D"] / 2, P["BC_D"] / 2 * np.cos(a), P["BC_D"] / 2 * np.sin(a))
    w = P["WALL"]
    arm = (x >= 12) & (x <= P["ARM_L"]) & (np.abs(y) <= P["ARM_W"] / 2) & (z >= 0) & (z <= P["ARM_H"])
    ch = (x >= 20) & (np.abs(y) < P["ARM_W"] / 2 - w) & (z > w) & (z < P["ARM_H"] - w)
    s |= arm & ~ch
    return s

BASE = list(TASKS)
if __name__ != "__main__":
    import tasks_hard  # noqa: E402,F401  (registers the hard set)
HARD = [n for n in TASKS if n not in BASE]
