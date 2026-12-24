"""Assembly set: machines made of several separate parts in their assembled position. Every part is registered as its own task '<assembly>.<part>'."""
import numpy as np, inspect
from tasks import TASKS, cyl, box, pi
ASM = {}
def inv(x): return np.tan(x) - x
def wrap(a, period): return (a + period / 2) % period - period / 2
def asm(name, params, edit, spec):
    ASM[name] = dict(params=params, edit=edit, spec=inspect.cleandoc(spec), parts=[])
def part(a, name, loose, feats):
    def deco(f):
        n = f"{a}.{name}"; ASM[a]["parts"].append(name)
        TASKS[n] = dict(domain="assembly", params=ASM[a]["params"], edit=ASM[a]["edit"], loose=loose, feats=feats, spec="", occ=f); return f
    return deco
def tooth(q, r, rb, z, j):
    """Half angle of an involute tooth at radius q (radial flank below the base circle); j = circumferential thinning at the pitch radius r."""
    al = np.arccos(rb / r); return pi / (2 * z) - j / (2 * r) + inv(al) - inv(np.arccos(np.clip(rb / np.maximum(q, rb), 0, 1)))
def hull2(x, y, a, r1, r2):
    """Convex hull of circle r1 at (0,0) and circle r2 at (a,0)."""
    s = (r2 - r1) / a; c = np.sqrt(1 - s * s); ay = np.abs(y); t = x * c + ay * s; dist = ay * c - x * s  # along / across the tangent line, which touches both circles
    return np.where(t <= 0, np.hypot(x, y) <= r1, np.where(t >= a * c, np.hypot(x - a, y) <= r2, dist <= r1))

# ---------------------------------------------------------------- helical gearbox
asm("helical_gearbox", dict(MN=2, Z1=18, Z2=36, BETA=20, ALPHA=20, WIDTH=20, BL=0.15, CL=4, WALL=6), ("BETA", 30),
    """Single-stage helical gearbox: 6 separate parts, all in their assembled position. Both axes are parallel to Z: pinion axis at x=0, y=0; gear axis at x=A, y=0. Angles in degrees.
    Gear data: transverse module mt=MN/cos(BETA); transverse pressure angle at=atan(tan(ALPHA)/cos(BETA)); pitch radii r1=mt*Z1/2, r2=mt*Z2/2; centre distance A=r1+r2; for each gear: base radius rb=r*cos(at), tip radius
    ra=r+MN, root radius rf=r-1.25*MN. inv(u)=tan(u)-u with u in radians. A tooth has, at radius q between rf and ra, the half angle (radians) h(q)=pi/(2*Z) - BL/(2*r) + inv(at) - inv(acos(rb/q)); for q<rb use h(rb) (radial flanks). Everything inside rf is solid.
    Teeth fill 0<=z<=WIDTH and are twisted linearly with z (true helicoid): the tooth centre lines of the pinion are at the angle 2*pi*i/Z1 + z*tan(BETA)/r1 about the pinion axis; those of the gear at pi + pi/Z2 + 2*pi*i/Z2 - z*tan(BETA)/r2 about the gear axis
    (angles counter-clockwise from +X, so a pinion tooth meets a gear tooth space on the line between the axes at z=0).
    Part "pinion": pinion teeth and body, fused with a shaft of diameter 16 from z=-22 to z=WIDTH+55.
    Part "gear": gear teeth and body with a bore of diameter 24.1, a keyway |y|<=4.05, A<=x<=A+15.3 through the whole width, and six lightening through holes of diameter 9 on radius 23 about the gear axis at 30, 90, 150, ... degrees.
    Part "shaft": output shaft on the gear axis: diameter 20 for z=-22 to -8, collar diameter 32 for z=-8 to -0.2, diameter 24 for z=-0.2 to WIDTH+2, diameter 20 for z=WIDTH+2 to WIDTH+60; a key seat removes x>=A+8, |y|<=4 for 2<=z<=WIDTH-2.
    Part "key": box A+8.1<=x<=A+15.1, |y|<=3.95, 2.1<=z<=WIDTH-2.1.
    Housing outline: O(d) is the convex hull of a circle of radius ra1+CL+WALL+d about the pinion axis and a circle of radius ra2+CL+WALL+d about the gear axis. Six screw ears: vertical cylinders of radius 7 with a through hole of diameter 5.5, centred at distance ra1+CL+WALL+4 from the pinion axis
    at angles 120, 180, 240 degrees and at distance ra2+CL+WALL+4 from the gear axis at angles 60, 0, -60 degrees.
    Part "housing": O(0) and the ears for -22<=z<=WIDTH+10, minus the cavity O(-WALL) for z>=-10 (an ear never fills the cavity), minus the ear holes, minus bearing bores through the floor: diameter 32 on the pinion axis, diameter 42 on the gear axis.
    Part "cover": O(0) and the ears for WIDTH+10<=z<=WIDTH+22, plus a centring rim between O(-WALL-0.2) and O(-WALL-3.2) for WIDTH+7<=z<=WIDTH+10, minus the same ear holes and the same two bearing bores.""")
def _hg(P):
    b = np.radians(P["BETA"]); mt = P["MN"] / np.cos(b); at = np.arctan(np.tan(np.radians(P["ALPHA"])) / np.cos(b)); r1, r2 = mt * P["Z1"] / 2, mt * P["Z2"] / 2
    return b, at, r1, r2, r1 + r2
def _teeth(P, x, y, z, r, Z, ph, tw):
    b, at = _hg(P)[:2]; q = np.hypot(x, y); a = np.arctan2(y, x) - ph - tw * z * np.tan(b) / r; m = P["MN"]
    return (z >= 0) & (z <= P["WIDTH"]) & ((q <= r - 1.25 * m) | ((q <= r + m) & (np.abs(wrap(a, 2 * pi / Z)) <= tooth(q, r, r * np.cos(at), Z, P["BL"]))))
def _ears(P, x, y, R):
    _, _, r1, r2, A = _hg(P); o = P["MN"] + P["CL"] + P["WALL"] + 4; s = np.zeros(len(x), bool)
    for c, r, an in ((0, r1 + o, (120, 180, 240)), (A, r2 + o, (60, 0, -60))):
        for t in np.radians(an): s |= cyl(x, y, R, c + r * np.cos(t), r * np.sin(t))
    return s
def _O(P, x, y, d): _, _, r1, r2, A = _hg(P); o = P["MN"] + P["CL"] + P["WALL"] + d; return hull2(x, y, A, r1 + o, r2 + o)
def _bores(P, x, y): return cyl(x, y, 16) | cyl(x, y, 21, _hg(P)[4])
def _hb(z0, z1):
    def f(P): _, _, r1, r2, A = _hg(P); R = r2 + 25; return ((-r1 - 27, -R - 2, z0(P)), (A + R + 2, R + 2, z1(P)))
    return f
@part("helical_gearbox", "pinion", lambda P: ((-30, -30, -23), (30, 30, P["WIDTH"] + 56)), lambda P: [box(_hg(P)[2], 0, z, 9, 14, 5) for z in (3, 10, 17)] + [box(0, _hg(P)[2], 10, 14, 9, 18), box(0, 0, 50, 20, 20, 20)])
def _(P, X): x, y, z = X.T; return _teeth(P, x, y, z, _hg(P)[2], P["Z1"], 0, 1) | (cyl(x, y, 8) & (z >= -22) & (z <= P["WIDTH"] + 55))
@part("helical_gearbox", "gear", lambda P: ((_hg(P)[2] - 6, -52, -1), (_hg(P)[4] + 52, 52, P["WIDTH"] + 1)), lambda P: [box(_hg(P)[2], 0, z, 9, 14, 5) for z in (3, 10, 17)] + [box(_hg(P)[4], _hg(P)[3], 10, 14, 9, 18), box(_hg(P)[4] + 13, 0, 10, 8, 12, 18), box(_hg(P)[4], 23, 10, 14, 14, 18)])
def _(P, X):
    x, y, z = X.T; r, A = _hg(P)[3:]; u = x - A; s = _teeth(P, u, y, z, r, P["Z2"], pi + pi / P["Z2"], -1) & ~cyl(u, y, 12.05) & ~((np.abs(y) <= 4.05) & (u >= 0) & (u <= 15.3))
    for t in pi / 6 + pi / 3 * np.arange(6): s &= ~cyl(u, y, 4.5, 23 * np.cos(t), 23 * np.sin(t))
    return s
@part("helical_gearbox", "shaft", lambda P: ((_hg(P)[4] - 17, -17, -23), (_hg(P)[4] + 17, 17, P["WIDTH"] + 61)), lambda P: [box(_hg(P)[4] + 10, 0, 10, 6, 10, 20), box(_hg(P)[4] + 12, 0, -4, 12, 12, 12), box(_hg(P)[4] + 10, 0, 22, 6, 12, 6)])
def _(P, X):
    x, y, z = X.T; r = np.hypot(x - _hg(P)[4], y); W = P["WIDTH"]
    R = np.where(z < -8, 10, np.where(z < -.2, 16, np.where(z < W + 2, 12, 10))); return (z >= -22) & (z <= W + 60) & (r <= R) & ~((x >= _hg(P)[4] + 8) & (np.abs(y) <= 4) & (z >= 2) & (z <= W - 2))
@part("helical_gearbox", "key", lambda P: ((_hg(P)[4] + 7, -5, 1), (_hg(P)[4] + 16, 5, P["WIDTH"] - 1)), lambda P: [box(_hg(P)[4] + 11.6, 0, 3, 9, 10, 5)])
def _(P, X): x, y, z = X.T; u = x - _hg(P)[4]; return (u >= 8.1) & (u <= 15.1) & (np.abs(y) <= 3.95) & (z >= 2.1) & (z <= P["WIDTH"] - 2.1)
@part("helical_gearbox", "housing", _hb(lambda P: -23, lambda P: P["WIDTH"] + 11), lambda P: [box(0, 0, -16, 40, 40, 14), box(_hg(P)[4], 0, -16, 50, 50, 14), box(-_hg(P)[2] - 14, 0, 10, 22, 20, 30), box(_hg(P)[4] / 2, _hg(P)[3] + 4, 10, 30, 30, 30), box(_hg(P)[4] + _hg(P)[3] + 14, 0, 10, 22, 20, 30)])
def _(P, X):
    x, y, z = X.T; s = (_O(P, x, y, 0) | _ears(P, x, y, 7)) & (z >= -22) & (z <= P["WIDTH"] + 10)
    return s & ~(_O(P, x, y, -P["WALL"]) & (z >= -10)) & ~_ears(P, x, y, 2.75) & ~(_bores(P, x, y) & (z <= -9.99))
@part("helical_gearbox", "cover", _hb(lambda P: P["WIDTH"] + 6, lambda P: P["WIDTH"] + 23), lambda P: [box(0, 0, P["WIDTH"] + 16, 40, 40, 10), box(_hg(P)[4], 0, P["WIDTH"] + 16, 50, 50, 10), box(-_hg(P)[2] - 5, 0, P["WIDTH"] + 9, 14, 20, 6), box(_hg(P)[4] + _hg(P)[3] + 14, 0, P["WIDTH"] + 16, 22, 20, 14)])
def _(P, X):
    x, y, z = X.T; W = P["WIDTH"]; s = (_O(P, x, y, 0) | _ears(P, x, y, 7)) & (z >= W + 10) & (z <= W + 22)
    s |= (z >= W + 7) & (z <= W + 10) & _O(P, x, y, -P["WALL"] - .2) & ~_O(P, x, y, -P["WALL"] - 3.2); return s & ~_ears(P, x, y, 2.75) & ~(_bores(P, x, y) & (z >= W + 9.99))

# ---------------------------------------------------------------- planetary gearbox
asm("planetary", dict(MOD=1.5, ZS=18, ZP=15, N_PL=3, ALPHA=20, WIDTH=12, BL=0.15, RIM=6), ("ZS", 24),
    """Planetary gear stage: separate parts, all in their assembled meshing position, spur gears, all axes parallel to Z. Sun ZS teeth, N_PL=3 planets with ZP teeth (ZP is odd), ring gear with ZR=ZS+2*ZP internal teeth. For a gear with Z teeth: pitch radius r=MOD*Z/2,
    base radius rb=r*cos(ALPHA) (ALPHA in degrees). inv(u)=tan(u)-u, u in radians. External teeth (sun, planets): tip radius r+MOD, root radius r-1.25*MOD, half angle of a tooth at radius q: pi/(2*Z) - BL/(2*r) + inv(ALPHA) - inv(acos(rb/q)), for q<rb the value at rb;
    everything inside the root radius is solid. Internal teeth (ring): the tooth SPACES have the half angle pi/(2*ZR) + BL/(2*r) + inv(ALPHA) - inv(acos(rb/q)) at radius q, reach from the ring's inner radius r-MOD out to r+1.25*MOD; the ring is solid between the spaces.
    Position: the sun is centred on the Z axis and has a tooth centred on the +X direction. Planet i (i=0,1,2) has its axis at angle p=2*pi*i/3 at distance r_sun+r_planet. Each planet is rotated so that it meshes with the sun: seen from the planet axis, a tooth space of the planet is centred
    exactly opposite a sun tooth on the line of centres (for general positions the planet's tooth centre lines are at p*(1+ZS/ZP) + pi + pi/ZP + 2*pi*k/ZP). The ring is rotated so that it meshes with the planets (find its phase: where a planet tooth points radially outward on the line of centres, the ring has a tooth space). All gears fill 0<=z<=WIDTH.
    Part "sun": sun gear with a shaft of diameter 14 from z=-20 to z=WIDTH, and a hexagonal blind hole (across flats 6, two flats perpendicular to X) from z=-20 to z=-8.
    Parts "planet0", "planet1", "planet2": planet gears with a through bore of diameter 8.3.
    Part "ring": ring gear with outer radius r_ring+1.25*MOD+RIM and six through holes of diameter 3.4 on radius r_ring+1.25*MOD+RIM/2 at angles 30, 90, 150, ... degrees.
    Part "carrier": disc of radius r_sun+r_planet+8 for WIDTH+0.5<=z<=WIDTH+6.5; three pins of diameter 8 on the planet axes from z=1 to z=WIDTH+0.5; output shaft of diameter 18 from z=WIDTH+6.5 to z=WIDTH+30 with a flat that removes x>=7 for z>=WIDTH+12.""")
def _pl(P): m = P["MOD"]; return m * P["ZS"] / 2, m * P["ZP"] / 2, m * (P["ZS"] + 2 * P["ZP"]) / 2, np.cos(np.radians(P["ALPHA"]))
def _spur(P, x, y, z, Z, ph): r = P["MOD"] * Z / 2; q = np.hypot(x, y); return (z >= 0) & (z <= P["WIDTH"]) & ((q <= r - 1.25 * P["MOD"]) | ((q <= r + P["MOD"]) & (np.abs(wrap(np.arctan2(y, x) - ph, 2 * pi / Z)) <= tooth(q, r, r * _pl(P)[3], Z, P["BL"]))))
@part("planetary", "sun", lambda P: ((-21, -21, -21), (21, 21, 13)), lambda P: [box(_pl(P)[0], 0, 6, 5, 8, 11), box(0, _pl(P)[0], 6, 8, 5, 11), box(0, 0, -14, 9, 9, 13)])
def _(P, X): x, y, z = X.T; from tasks import hexa; return (_spur(P, x, y, z, P["ZS"], 0) | (cyl(x, y, 7) & (z >= -20) & (z <= P["WIDTH"]))) & ~(hexa(x, y, 6) & (z <= -8))
def _mk(i):
    p = 2 * pi * i / 3
    def c(P): a = sum(_pl(P)[:2]); return a * np.cos(p), a * np.sin(p)
    def loose(P): cx, cy = c(P); return ((cx - 14, cy - 14, -1), (cx + 14, cy + 14, 13))
    def feats(P): cx, cy = c(P); r = _pl(P)[1]; return [box(cx + r * np.cos(p + t), cy + r * np.sin(p + t), 6, 7, 7, 11) for t in (0, pi)] + [box(cx, cy, 6, 11, 11, 11)]
    @part("planetary", f"planet{i}", loose, feats)
    def _(P, X): x, y, z = X.T; cx, cy = c(P); return _spur(P, x - cx, y - cy, z, P["ZP"], p * (1 + P["ZS"] / P["ZP"]) + pi + pi / P["ZP"]) & ~cyl(x, y, 4.15, cx, cy)
for i in range(3): _mk(i)
@part("planetary", "ring", lambda P: ((-_pl(P)[2] - 9, -_pl(P)[2] - 9, -1), (_pl(P)[2] + 9, _pl(P)[2] + 9, 13)), lambda P: [box(_pl(P)[2] * np.cos(t), _pl(P)[2] * np.sin(t), 6, 7, 7, 11) for t in (0, 2 * pi / 3, 1.)] + [box((_pl(P)[2] + 4.9) * np.cos(pi / 6), (_pl(P)[2] + 4.9) * np.sin(pi / 6), 6, 5, 5, 11)])
def _(P, X):
    x, y, z = X.T; r = _pl(P)[2]; Z = P["ZS"] + 2 * P["ZP"]; q = np.hypot(x, y); m = P["MOD"]; sp = (q <= r + 1.25 * m) & (np.abs(wrap(np.arctan2(y, x), 2 * pi / Z)) <= tooth(q, r, r * _pl(P)[3], Z, -P["BL"]))
    s = (z >= 0) & (z <= P["WIDTH"]) & (q >= r - m) & (q <= r + 1.25 * m + P["RIM"]) & ~sp; R = r + 1.25 * m + P["RIM"] / 2
    for t in pi / 6 + pi / 3 * np.arange(6): s &= ~cyl(x, y, 1.7, R * np.cos(t), R * np.sin(t))
    return s
@part("planetary", "carrier", lambda P: ((-40, -40, 0), (40, 40, P["WIDTH"] + 31)), lambda P: [box(sum(_pl(P)[:2]) * np.cos(t), sum(_pl(P)[:2]) * np.sin(t), 7, 11, 11, 11) for t in (0, 2 * pi / 3, 4 * pi / 3)] + [box(8, 0, P["WIDTH"] + 20, 5, 12, 20)])
def _(P, X):
    x, y, z = X.T; W = P["WIDTH"]; a = sum(_pl(P)[:2]); s = cyl(x, y, a + 8) & (z >= W + .5) & (z <= W + 6.5)
    for t in 2 * pi / 3 * np.arange(3): s |= cyl(x, y, 4, a * np.cos(t), a * np.sin(t)) & (z >= 1) & (z <= W + .5)
    return s | (cyl(x, y, 9) & (z >= W + 6.5) & (z <= W + 30) & ~((x >= 7) & (z >= W + 12)))

# ---------------------------------------------------------------- cycloidal drive
asm("cycloidal", dict(N_PINS=12, R=40, RP=4, E=1.5, GAP=0.1, T=8, N_OUT=6, R_OUT=22, D_OUT=6), ("N_PINS", 16),
    """Cycloidal speed reducer with two discs offset by 180 degrees: 5 separate parts in their assembled position, all axes parallel to Z. N_PINS is even; a disc has N_PINS-1 lobes.
    Part "housing": ring from radius R to radius R+8 for -4<=z<=2*T+2, fused with N_PINS half-embedded round pins of radius RP centred on radius R at angles 2*pi*k/N_PINS for -4<=z<=2*T+2, and a floor disc of radius R+8 for -4<=z<=-1 with a central hole of radius 11.
    Part "disc1": 0<=z<=T, centred on (E,0). Its outline, in coordinates relative to (E,0), is the closed curve for t from 0 to 2*pi (radians), with Q=RP+GAP: s=atan2( sin((1-N_PINS)*t), R/(E*N_PINS) - cos((1-N_PINS)*t) );
    X(t)=R*cos(t) - Q*cos(t+s) - E*cos(N_PINS*t); Y(t)=-( R*sin(t) - Q*sin(t+s) - E*sin(N_PINS*t) ). It has a central bore of radius 10.1 and N_OUT through holes of radius D_OUT/2+E+GAP on radius R_OUT at angles 2*pi*k/N_OUT, all relative to (E,0).
    Part "disc2": disc1 turned by 180 degrees about the Z axis and moved up to T+0.5<=z<=2*T+0.5.
    Part "camshaft": input shaft of diameter 10 on the Z axis from z=-20 to z=2*T+1.5, fused with an eccentric of radius 10 centred on (E,0) for 0<=z<=T, one centred on (-E,0) for T+0.5<=z<=2*T+0.5, and a spacer of radius 7 on the Z axis for T<=z<=T+0.5.
    Part "output": flange disc of radius 30 for 2*T+2<=z<=2*T+8, N_OUT pins of diameter D_OUT on radius R_OUT about the Z axis at angles 2*pi*k/N_OUT from z=0.5 to z=2*T+2, and an output shaft of diameter 20 from z=2*T+8 to z=2*T+30 with a blind threaded-insert hole of diameter 6 from the top, 12 deep.""")
def _outline(P):
    N, R, E, Q = P["N_PINS"], P["R"], P["E"], P["RP"] + P["GAP"]; t = np.linspace(0, 2 * pi, 40001)[:-1]; s = np.arctan2(np.sin((1 - N) * t), R / (E * N) - np.cos((1 - N) * t))
    x, y = R * np.cos(t) - Q * np.cos(t + s) - E * np.cos(N * t), -(R * np.sin(t) - Q * np.sin(t + s) - E * np.sin(N * t)); a = np.arctan2(y, x); o = np.argsort(a); return a[o], np.hypot(x, y)[o]
def _disc(P, x, y):
    a, r = _outline(P); s = (np.hypot(x, y) <= np.interp(np.arctan2(y, x), a, r, period=2 * pi)) & ~cyl(x, y, 10.1)
    for k in range(P["N_OUT"]): t = 2 * pi * k / P["N_OUT"]; s &= ~cyl(x, y, P["D_OUT"] / 2 + P["E"] + P["GAP"], P["R_OUT"] * np.cos(t), P["R_OUT"] * np.sin(t))
    return s
_cb = lambda z0, z1, R=49: (lambda P: ((-R, -R, z0), (R, R, z1)))
@part("cycloidal", "housing", _cb(-5, 19), lambda P: [box(37 * np.cos(t), 37 * np.sin(t), 8, 9, 9, 18) for t in (0, 2 * pi / P["N_PINS"], pi / 2)] + [box(0, 0, -2.5, 26, 26, 5)])
def _(P, X):
    x, y, z = X.T; q = np.hypot(x, y); R = P["R"]; s = (q >= R) & (q <= R + 8)
    for k in range(P["N_PINS"]): t = 2 * pi * k / P["N_PINS"]; s |= cyl(x, y, P["RP"], R * np.cos(t), R * np.sin(t))
    return (z >= -4) & (z <= 2 * P["T"] + 2) & (s | ((q <= R + 8) & (z <= -1))) & (q >= 11)
@part("cycloidal", "disc1", _cb(-1, 9, 42), lambda P: [box(1.5 + 37 * np.cos(t), 37 * np.sin(t), 4, 7, 12, 7) for t in (0, 1, 2.2, 3.1)] + [box(23.5, 0, 4, 12, 12, 7), box(1.5, 0, 4, 24, 24, 7)])
def _(P, X): x, y, z = X.T; return (z >= 0) & (z <= P["T"]) & _disc(P, x - P["E"], y)
@part("cycloidal", "disc2", _cb(7, 18, 42), lambda P: [box(-1.5 - 37 * np.cos(t), -37 * np.sin(t), 12.5, 7, 12, 7) for t in (0, 1, 2.2, 3.1)] + [box(-23.5, 0, 12.5, 12, 12, 7), box(-1.5, 0, 12.5, 24, 24, 7)])
def _(P, X): x, y, z = X.T; return (z >= P["T"] + .5) & (z <= 2 * P["T"] + .5) & _disc(P, -x - P["E"], -y)
@part("cycloidal", "camshaft", _cb(-21, 18.5, 13), lambda P: [box(0, 0, 4, 26, 26, 7), box(0, 0, 12.5, 26, 26, 7), box(0, 0, -10, 13, 13, 16)])
def _(P, X):
    x, y, z = X.T; T = P["T"]; return (cyl(x, y, 5) & (z >= -20) & (z <= 2 * T + 1.5)) | (cyl(x, y, 10, P["E"]) & (z >= 0) & (z <= T)) | (cyl(x, y, 10, -P["E"]) & (z >= T + .5) & (z <= 2 * T + .5)) | (cyl(x, y, 7) & (z >= T) & (z <= T + .5))
@part("cycloidal", "output", _cb(0, 47, 31), lambda P: [box(22, 0, 9, 9, 9, 16), box(-11, 22 * np.sin(pi / 3), 9, 9, 9, 16), box(0, 0, 40, 10, 10, 11)])
def _(P, X):
    x, y, z = X.T; T = 2 * P["T"]; s = (cyl(x, y, 30) & (z >= T + 2) & (z <= T + 8)) | (cyl(x, y, 10) & (z >= T + 8) & (z <= T + 30) & ~(cyl(x, y, 3) & (z >= T + 18)))
    for k in range(P["N_OUT"]): t = 2 * pi * k / P["N_OUT"]; s |= cyl(x, y, P["D_OUT"] / 2, P["R_OUT"] * np.cos(t), P["R_OUT"] * np.sin(t)) & (z >= .5) & (z <= T + 2)
    return s
