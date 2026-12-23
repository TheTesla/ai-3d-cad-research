"""Hard set: nine functional machine parts and assemblies. Same grading principle as tasks.py."""
import numpy as np
from tasks import task, box, cyl, hexa, pi


def polar(X): return np.hypot(X[:, 0], X[:, 1]), np.arctan2(X[:, 1], X[:, 0])
def wrap(a, period): return (a + period / 2) % period - period / 2


@task("heat_exchanger", "hard", dict(LX=60, LY=40, LZ=40, WALL=2, CELL=20, LEVEL=0.35), ("CELL", 16),
      lambda P: ((-31, -21, -21), (31, 21, 21)),
      lambda P: [box(0, 0, 0, 30, 24, 24), box(29, 0, 0, 2, 34, 34), box(-29, 0, 0, 2, 34, 34), box(0, 19, 0, 54, 2, 34), box(0, 0, 19, 50, 34, 2)],
      """Cross-flow heat exchanger with a gyroid minimal-surface core, one solid. Outer block LX x LY x LZ centred on the origin.
      Let g(x,y,z) = sin(k*x)*cos(k*y) + sin(k*y)*cos(k*z) + sin(k*z)*cos(k*x), k = 2*pi/CELL. The separating wall is everywhere where
      abs(g) <= LEVEL; it divides the inside into channel A (g > LEVEL) and channel B (g < -LEVEL). The outer walls are WALL thick on all
      six sides. Fluid A flows along X: both walls perpendicular to X (abs(x) > LX/2-WALL) are open exactly where g > LEVEL. Fluid B flows
      along Y: both walls perpendicular to Y (abs(y) > LY/2-WALL) are open exactly where g < -LEVEL. The walls perpendicular to Z are closed.
      Where wall layers overlap at the block's edges and corners, a point is open only if every wall layer it belongs to is open there.""")
def _(P, X):
    k = 2 * pi / P["CELL"]; s, c = np.sin(k * X), np.cos(k * X); g = s[:, 0] * c[:, 1] + s[:, 1] * c[:, 2] + s[:, 2] * c[:, 0]
    a = np.abs(X); w = P["WALL"]; L = P["LEVEL"]
    wx, wy, wz = a[:, 0] > P["LX"] / 2 - w, a[:, 1] > P["LY"] / 2 - w, a[:, 2] > P["LZ"] / 2 - w
    inb = (a[:, 0] <= P["LX"] / 2) & (a[:, 1] <= P["LY"] / 2) & (a[:, 2] <= P["LZ"] / 2)
    return inb & ((np.abs(g) <= L) | (wx & (g <= L)) | (wy & (g >= -L)) | wz)


@task("tool_changer", "hard", dict(SIDE=70, CORNER_R=8, T=12, V_DEPTH=4, V_R1=20, V_R2=32, BORE_R=10, LUG_R=15, WINDOW=40, LOCK=60, UC_Z1=4, UC_Z2=8, SCREW_X=27, SCREW_D=4.4, CB_D=8, CB_DEPTH=4.5, PIN_D=1.8, PIN_N=5, PIN_PITCH=3), ("WINDOW", 54),
      lambda P: ((-36, -36, -1), (36, 36, 13)),
      lambda P: [box(26 * np.cos(a), 26 * np.sin(a), 10, 7, 7, 4) for a in pi / 2 + 2 * pi / 3 * np.arange(3)] + [box(12.5 * np.cos(a), 12.5 * np.sin(a), z, 5, 5, 3) for a in 2 * pi / 3 * np.arange(3) + pi / 9 for z in (2, 6, 10)] + [box(12.5 * np.cos(a), 12.5 * np.sin(a), 6, 5, 5, 3.6) for a in 2 * pi / 3 * np.arange(3) + pi / 3] + [box(27, 27, 6, 9, 9, 11), box(0, -27.5, 6, 15, 5, 11)],
      """Tool-changer master plate with a Maxwell kinematic coupling and a bayonet lock. Square plate SIDE x SIDE centred on the Z axis,
      z=0 to z=T, vertical corners rounded with CORNER_R. (1) Three radial 90-degree V-grooves in the top face, at azimuths 90, 210 and 330
      degrees: with s the coordinate along the groove azimuth and t the perpendicular horizontal coordinate, remove V_R1 <= s <= V_R2,
      z > T - (V_DEPTH - abs(t)). (2) Coaxial through bore of radius BORE_R. (3) Three entry windows through the full thickness: polar radius
      <= LUG_R and azimuth within +-WINDOW/2 degrees of 0, 120 and 240 degrees. (4) Three locking pockets, only between z=UC_Z1 and z=UC_Z2:
      polar radius <= LUG_R and azimuth from -WINDOW/2 to WINDOW/2+LOCK degrees relative to 0, 120 and 240 degrees. (5) Four screw holes at
      (+-SCREW_X,+-SCREW_X): through diameter SCREW_D, counterbore diameter CB_D from the top face, CB_DEPTH deep. (6) 2*PIN_N spring-pin
      through holes of diameter PIN_D: PIN_N columns with spacing PIN_PITCH in x centred on x=0, rows at y=-26 and y=-29.""")
def _(P, X):
    x, y, z = X.T; h, r0 = P["SIDE"] / 2, P["CORNER_R"]; ax, ay = np.abs(x), np.abs(y); r, a = polar(X); T = P["T"]
    s = (ax <= h) & (ay <= h) & (z >= 0) & (z <= T) & ~((ax > h - r0) & (ay > h - r0) & (np.hypot(ax - h + r0, ay - h + r0) > r0))
    for q in np.radians([90, 210, 330]):
        u, t = x * np.cos(q) + y * np.sin(q), -x * np.sin(q) + y * np.cos(q)
        s &= ~((u >= P["V_R1"]) & (u <= P["V_R2"]) & (z > T - (P["V_DEPTH"] - np.abs(t))) & (np.abs(t) < P["V_DEPTH"]))
    d = (np.degrees(a) + P["WINDOW"] / 2) % 120
    s &= ~(r <= P["BORE_R"]) & ~((r <= P["LUG_R"]) & (d <= P["WINDOW"])) & ~((r <= P["LUG_R"]) & (d <= P["WINDOW"] + P["LOCK"]) & (z >= P["UC_Z1"]) & (z <= P["UC_Z2"]))
    q = np.hypot(ax - P["SCREW_X"], ay - P["SCREW_X"]); s &= ~(q <= P["SCREW_D"] / 2) & ~((q <= P["CB_D"] / 2) & (z >= T - P["CB_DEPTH"]))
    for i in range(P["PIN_N"]):
        for yy in (-26, -29): s &= ~cyl(x, y, P["PIN_D"] / 2, (i - (P["PIN_N"] - 1) / 2) * P["PIN_PITCH"], yy)
    return s


def _rob(P):
    q1, t1 = np.radians(P["Q1"]), np.radians(P["Q2"]); t2 = t1 + np.radians(P["Q3"]); t3 = t2 + np.radians(P["Q4"])
    e = np.array([np.cos(q1), np.sin(q1), 0]); a = np.array([-np.sin(q1), np.cos(q1), 0]); k = np.array([0, 0, 1.0])
    d = [np.sin(t) * e + np.cos(t) * k for t in (t1, t2, t3)]; S = np.array([0, 0, P["H1"]], float); E = S + P["L1"] * d[0]; W = E + P["L2"] * d[1]; T = W + P["L3"] * d[2]
    return a, d, S, E, W, T


@task("robot_arm", "hard", dict(Q1=30, Q2=20, Q3=60, Q4=50, H1=100, L1=160, L2=130, L3=50, GRIP=24), ("Q3", 85),
      lambda P: ((-60, -60, -5), (320, 230, 330)),
      lambda P: [box(*p, 60, 60, 60) for p in _rob(P)[2:]] + [box(*(_rob(P)[5] + 25 * _rob(P)[1][2]), 46, 46, 46), box(*((_rob(P)[2] + _rob(P)[3]) / 2), 50, 50, 50)],
      """Posed serial robot arm as one fused solid (forward kinematics). Angles in degrees. Horizontal unit vector e=(cos Q1, sin Q1, 0),
      joint axis a=(-sin Q1, cos Q1, 0), k=(0,0,1). Pitch angles from the vertical: t1=Q2, t2=Q2+Q3, t3=Q2+Q3+Q4, link directions
      di = sin(ti)*e + cos(ti)*k. Joint centres: shoulder S=(0,0,H1), elbow E=S+L1*d1, wrist W=E+L2*d2, flange F=W+L3*d3. Bodies: base cylinder
      radius 40, z=0..40; column cylinder radius 25, z=40..H1, both on the Z axis; joint housings = cylinders centred at S, E, W with axis a, radius
      24, 20, 15 and total length 60, 50, 40; links = cylinders with flat ends from S to E radius 16, E to W radius 12, W to F radius 9; gripper palm = box
      from F to F+10*d3 along d3, 50 wide along a, 20 thick along the third direction n = a x d3, centred on the wrist axis; two fingers = boxes from
      F+10*d3 to F+40*d3, 14 thick along n (centred), 6 wide along a, with inner faces at distances +GRIP/2 and -GRIP/2 from the wrist axis along a.""")
def _(P, X):
    a, d, S, E, W, F = _rob(P); r = np.hypot(X[:, 0], X[:, 1]); z = X[:, 2]
    def rod(A, u, R, l0, l1): v = X - A; h = v @ u; return (h >= l0) & (h <= l1) & (np.linalg.norm(v - h[:, None] * u, axis=1) <= R)
    s = ((r <= 40) & (z >= 0) & (z <= 40)) | ((r <= 25) & (z >= 40) & (z <= P["H1"]))
    s |= rod(S, a, 24, -30, 30) | rod(E, a, 20, -25, 25) | rod(W, a, 15, -20, 20) | rod(S, d[0], 16, 0, P["L1"]) | rod(E, d[1], 12, 0, P["L2"]) | rod(W, d[2], 9, 0, P["L3"])
    v = X - F; h, w, n = v @ d[2], np.abs(v @ a), np.abs(v @ np.cross(a, d[2]))
    return s | ((h >= 0) & (h <= 10) & (w <= 25) & (n <= 10)) | ((h >= 10) & (h <= 40) & (n <= 7) & (w >= P["GRIP"] / 2) & (w <= P["GRIP"] / 2 + 6))


@task("printer", "hard", dict(W=400, D=400, H=450, B=20, BED=235, BED_Z=300, X_POS=60, Y_POS=-40, CAR=50), ("Y_POS", 70),
      lambda P: ((-205, -205, -5), (205, 205, 485)),
      lambda P: [box(P["X_POS"], P["Y_POS"], 470, 56, 56, 40), box(P["X_POS"], P["Y_POS"], 415, 26, 26, 60), box(P["X_POS"], P["Y_POS"], 384, 9, 9, 7), box(0, 0, 290, 200, 60, 40), box(190, 0, 150, 24, 24, 80), box(190, 190, 440, 40, 40, 60)],
      """Simplified CoreXY-style 3D printer as one fused solid, centred on the Z axis, floor z=0. Frame: twelve square beams of cross-section
      B x B forming the edges of the box |x|<=W/2, |y|<=D/2, 0<=z<=H (beams lie inside this box). Two lead screws: cylinders of diameter 12
      parallel to Z at x=+(W/2-B/2) and x=-(W/2-B/2), y=0, from z=0 to z=H. Bed: plate BED x BED x 5 centred on x=y=0, upper face at z=BED_Z; below it a cross
      beam B x B centred on y=0, |x|<=W/2-B/2, upper face at z=BED_Z-5. Gantry: beam B x B parallel to X, |x|<=W/2, centred on y=Y_POS, from z=H to z=H+B. Print head at
      (X_POS,Y_POS): carriage box CAR x CAR in x and y, z=H-10 to z=H+30; heat sink cylinder diameter 22, z=H-50 to z=H-10; heater block 20 (x) x 16 (y),
      z=H-62 to z=H-50, centred on the head axis; nozzle: cone from diameter 8 at z=H-62 to diameter 2 at z=H-68.""")
def _(P, X):
    x, y, z = X.T; ax, ay = np.abs(x), np.abs(y); W, D, H, B = P["W"] / 2, P["D"] / 2, P["H"], P["B"]
    ex, ey, ez = ax >= W - B, ay >= D - B, (z <= B) | (z >= H - B)
    s = (ax <= W) & (ay <= D) & (z >= 0) & (z <= H) & ((ex & ey) | (ex & ez) | (ey & ez))
    s |= cyl(ax, y, 6, W - B / 2) & (z >= 0) & (z <= H)
    s |= (ax <= P["BED"] / 2) & (ay <= P["BED"] / 2) & (z <= P["BED_Z"]) & (z >= P["BED_Z"] - 5)
    s |= (ax <= W - B / 2) & (ay <= B / 2) & (z <= P["BED_Z"] - 5) & (z >= P["BED_Z"] - 5 - B)
    u, v = x - P["X_POS"], y - P["Y_POS"]; r = np.hypot(u, v)
    s |= (ax <= W) & (np.abs(v) <= B / 2) & (z >= H) & (z <= H + B)
    s |= (np.abs(u) <= P["CAR"] / 2) & (np.abs(v) <= P["CAR"] / 2) & (z >= H - 10) & (z <= H + 30)
    s |= (r <= 11) & (z >= H - 50) & (z <= H - 10); s |= (np.abs(u) <= 10) & (np.abs(v) <= 8) & (z >= H - 62) & (z <= H - 50)
    return s | ((z >= H - 68) & (z <= H - 62) & (r <= 1 + 3 * (z - H + 68) / 6))


def _wt(P, r):
    ph = 2 / 3 * np.arctan(P["R"] / (P["TSR"] * r)); return 8 * pi * r / (P["N_BLADES"] * P["CL"]) * (1 - np.cos(ph)), ph - np.radians(P["ALPHA"])


@task("wind_rotor", "hard", dict(R=150, N_BLADES=3, TSR=6, CL=0.6, ALPHA=5, R_ROOT=12, HUB_R=18, HUB_H=15, NOSE=22, BORE_D=8), ("TSR", 4.5),
      lambda P: ((-152, -152, -32), (152, 152, 40)),
      lambda P: [box(x, 0, 0, 10, 30, 14) for x in (35, 70, 110, 140)] + [box(110 * np.cos(2 * pi / 3), 110 * np.sin(2 * pi / 3), 0, 24, 24, 10), box(0, 0, 25, 30, 30, 18)],
      """Wind-turbine rotor designed with the Schmitz (rotating-wake) optimum, one fused solid, rotor axis Z. N_BLADES identical blades, equally spaced about Z; the first
      one runs along +X for R_ROOT <= x <= R. At span position x: inflow angle phi = (2/3)*atan(R/(TSR*x)), chord c = 8*pi*x/(N_BLADES*CL)*(1-cos(phi)),
      twist b = phi - ALPHA (ALPHA in degrees). The section lies in the plane x = const with chord coordinate s = (y*cos(b) - z*sin(b))/c + 0.25 in [0,1] and height
      h = (y*sin(b) + z*cos(b))/c (so the quarter-chord point is on the X axis). It is a NACA 4418 profile with vertical thickness distribution: solid for
      yc(s)-yt(s) <= h <= yc(s)+yt(s), where yt = 5*0.18*(0.2969*sqrt(s) - 0.1260*s - 0.3516*s^2 + 0.2843*s^3 - 0.1036*s^4) and the camber line is
      yc = 0.04/0.16*(0.8*s - s^2) for s < 0.4, else yc = 0.04/0.36*(0.2 + 0.8*s - s^2). Hub: cylinder of radius HUB_R, |z| <= HUB_H; nose: upper half of an
      ellipsoid centred at (0,0,HUB_H) with radii HUB_R, HUB_R (x,y) and NOSE (z). A bore of diameter BORE_D on the Z axis from below up to z=HUB_H is removed from everything.""")
def _(P, X):
    x0, y0, z = X.T; s = (np.hypot(x0, y0) <= P["HUB_R"]) & (np.abs(z) <= P["HUB_H"])
    s |= (z >= P["HUB_H"]) & ((x0 ** 2 + y0 ** 2) / P["HUB_R"] ** 2 + ((z - P["HUB_H"]) / P["NOSE"]) ** 2 <= 1)
    for i in range(P["N_BLADES"]):
        t = 2 * pi * i / P["N_BLADES"]; x, y = x0 * np.cos(t) + y0 * np.sin(t), -x0 * np.sin(t) + y0 * np.cos(t)
        ok = (x >= P["R_ROOT"]) & (x <= P["R"]); c, b = _wt(P, np.where(ok, x, P["R"])); u = (y * np.cos(b) - z * np.sin(b)) / c + .25; h = (y * np.sin(b) + z * np.cos(b)) / c
        q = np.clip(u, 0, 1); yt = .9 * (.2969 * np.sqrt(q) - .1260 * q - .3516 * q ** 2 + .2843 * q ** 3 - .1036 * q ** 4); yc = np.where(q < .4, .25 * (.8 * q - q * q), .04 / .36 * (.2 + .8 * q - q * q))
        s |= ok & (u >= 0) & (u <= 1) & (np.abs(h - yc) <= yt)
    return s & ~((np.hypot(x0, y0) <= P["BORE_D"] / 2) & (z <= P["HUB_H"]))


@task("pump_impeller", "hard", dict(R2=50, R1=20, EYE_R=18, N_VANES=6, BETA=25, VANE_T=2.5, BACK_T=3, PASSAGE=10, FRONT_T=3, HUB_R=12, BORE_R=5, KEY_W=3, KEY_D=2), ("BETA", 35),
      lambda P: ((-52, -52, -1), (52, 52, 17)),
      lambda P: [box(35 * np.cos(a), 35 * np.sin(a), 8, 20, 20, 9.6) for a in (0, 1.2, 2.5, 4)] + [box(0, 0, 8, 26, 26, 15), box(5.5, 0, 6, 4, 5, 11), box(34, 0, 14.5, 26, 26, 2.8)],
      """Closed centrifugal pump impeller with backward-curved logarithmic-spiral vanes, one solid, axis Z. Back shroud: disc radius R2, z=0 to BACK_T. Front shroud: ring
      from radius EYE_R to R2, z=BACK_T+PASSAGE to BACK_T+PASSAGE+FRONT_T. Hub: cylinder radius HUB_R, z=0 to BACK_T+PASSAGE. N_VANES vanes fill the passage height
      (z=BACK_T to BACK_T+PASSAGE) for R1 <= r <= R2 (cylindrical ends): the centre line of vane i has polar angle a(r) = 2*pi*i/N_VANES - ln(r/R1)/tan(BETA), BETA in degrees;
      a point at radius r belongs to the vane if its angular distance to the centre line at the same r is at most VANE_T/(2*r*sin(BETA)). A bore of radius BORE_R through everything, and a
      keyway through the full height: 0 <= x <= BORE_R+KEY_D, |y| <= KEY_W/2, removed as well.""")
def _(P, X):
    x, y, z = X.T; r, a = polar(X); z1, z2 = P["BACK_T"], P["BACK_T"] + P["PASSAGE"]; b = np.radians(P["BETA"]); q = np.maximum(r, 1)
    s = ((r <= P["R2"]) & (z >= 0) & (z <= z1)) | ((r >= P["EYE_R"]) & (r <= P["R2"]) & (z >= z2) & (z <= z2 + P["FRONT_T"])) | ((r <= P["HUB_R"]) & (z >= 0) & (z <= z2))
    s |= (z >= z1) & (z <= z2) & (r >= P["R1"]) & (r <= P["R2"]) & (np.abs(wrap(a + np.log(q / P["R1"]) / np.tan(b), 2 * pi / P["N_VANES"])) <= P["VANE_T"] / (2 * q * np.sin(b)))
    return s & (r > P["BORE_R"]) & ~((x >= 0) & (x <= P["BORE_R"] + P["KEY_D"]) & (np.abs(y) <= P["KEY_W"] / 2))


@task("turbine", "hard", dict(N_BLADES=18, R_HUB=30, R_TIP=50, RM=40, B1=40, B2=-55, AX=18, T_MAX=3, SHROUD_T=3, DISC_H=20, WEB_H=8, BORE_R=6), ("B2", -35),
      lambda P: ((-54, -54, -11), (54, 54, 11)),
      lambda P: [box(40 * np.cos(a), 40 * np.sin(a), z, 14, 14, 5) for a in (0, 1.1, 3) for z in (-6, 0, 6)] + [box(18, 0, 0, 12, 12, 19)],
      """Shrouded axial turbine wheel (blisk) with free-vortex twisted blades, one solid, axis Z. Hub disc: radius R_HUB, |z| <= DISC_H/2, but in the web zone 12 < r < 24 only |z| <= WEB_H/2.
      Bore radius BORE_R. Outer shroud ring: R_TIP <= r <= R_TIP+SHROUD_T, |z| <= DISC_H/2. N_BLADES blades between r=R_HUB and r=R_TIP, |z| <= AX/2. In cylindrical coordinates, with
      t = z/AX + 1/2 in [0,1], m1(r) = tan(B1)*RM/r and m2(r) = tan(B2)*r/RM (B1, B2 in degrees), the camber line's circumferential offset is
      u(t,r) = AX*( m1*t + (m2-m1)*t^2/2 ) - AX*( m1/2 + (m2-m1)/8 ), and the circumferential half thickness is e(t) = T_MAX/2*sqrt(4*t*(1-t)). Blade i is the set of points with
      abs( r*(a - 2*pi*i/N_BLADES) - u(t,r) ) <= e(t), a being the polar angle (difference wrapped to the nearest blade).""")
def _(P, X):
    z = X[:, 2]; r, a = polar(X); q = np.maximum(r, 1); t = np.clip(z / P["AX"] + .5, 0, 1); m1, m2 = np.tan(np.radians(P["B1"])) * P["RM"] / q, np.tan(np.radians(P["B2"])) * q / P["RM"]
    u = P["AX"] * (m1 * t + (m2 - m1) * t * t / 2) - P["AX"] * (m1 / 2 + (m2 - m1) / 8); h = np.abs(z) <= P["DISC_H"] / 2
    s = (r <= P["R_HUB"]) & h & ((r <= 12) | (r >= 24) | (np.abs(z) <= P["WEB_H"] / 2)); s |= (r >= P["R_TIP"]) & (r <= P["R_TIP"] + P["SHROUD_T"]) & h
    s |= (r >= P["R_HUB"]) & (r <= P["R_TIP"]) & (np.abs(z) <= P["AX"] / 2) & (np.abs(wrap(a - u / q, 2 * pi / P["N_BLADES"])) * q <= P["T_MAX"] / 2 * np.sqrt(4 * t * (1 - t)))
    return s & (r > P["BORE_R"])


@task("extrusion_screw", "hard", dict(D=30, PITCH=30, FLIGHT_W=4, FEED_D=18, METER_D=25, L_FEED=100, L_COMP=70, L_METER=70, TIP_L=20, SHANK_D=20, SHANK_L=40, KEY_W=6, KEY_D=3.5), ("PITCH", 24),
      lambda P: ((-16, -16, -42), (16, 16, 262)),
      lambda P: [box(12, 0, z, 6, 10, 36) for z in (40, 135, 205)] + [box(-12, 0, 60, 6, 10, 36), box(8.5, 0, -20, 5, 8, 36), box(0, 0, 250, 20, 20, 18)],
      """Three-zone plasticating extruder screw, one solid, axis Z. Shank: cylinder diameter SHANK_D, z=-SHANK_L to 0, with a keyway along its whole length removing x >= SHANK_D/2-KEY_D, |y| <= KEY_W/2.
      Screw root (core), a body of revolution for 0 <= z <= L = L_FEED+L_COMP+L_METER: diameter FEED_D in the feed zone (z <= L_FEED), growing linearly from FEED_D to METER_D over the
      compression zone (length L_COMP), then METER_D in the metering zone. Conical tip from diameter METER_D at z=L to a point at z=L+TIP_L. One right-handed helical flight with outer
      diameter D and rectangular profile for 0 <= z <= L (cut off flat at both ends): at height z and polar angle a (radians) the flight is solid out to r = D/2 if the axial distance
      PITCH*abs(w) <= FLIGHT_W/2, where w = u - round(u) and u = z/PITCH - a/(2*pi).""")
def _(P, X):
    x, y, z = X.T; r, a = polar(X); L1 = P["L_FEED"]; L = L1 + P["L_COMP"] + P["L_METER"]
    core = np.interp(z, [0, L1, L1 + P["L_COMP"], L, L + P["TIP_L"]], np.array([P["FEED_D"], P["FEED_D"], P["METER_D"], P["METER_D"], 0]) / 2)
    s = (z >= 0) & (z <= L + P["TIP_L"]) & (r <= core); u = z / P["PITCH"] - a / (2 * pi)
    s |= (z >= 0) & (z <= L) & (r <= P["D"] / 2) & (P["PITCH"] * np.abs(u - np.round(u)) <= P["FLIGHT_W"] / 2)
    return s | ((z >= -P["SHANK_L"]) & (z <= 0) & (r <= P["SHANK_D"] / 2) & ~((x >= P["SHANK_D"] / 2 - P["KEY_D"]) & (np.abs(y) <= P["KEY_W"] / 2)))


@task("hotend", "hard", dict(N_FINS=9, FIN_R=11, FIN_T=1.2, CORE_R=6, BREAK_R=2.2, FIL_R=1, HEATER_D=6, TH_D=3, ORIFICE_R=0.4), ("N_FINS", 12),
      lambda P: ((-12, -12, 4), (13, 12, 73)),
      lambda P: [box(9, 0, 43, 4, 10, 26), box(0, 0, 28, 5, 5, 3.6), box(7, 0, 20, 8, 15, 8), box(-5, -4, 20, 4.5, 9, 4.5), box(0, 0, 8, 4, 4, 6), box(0, 0, 65, 17, 17, 5.6)],
      """Extruder hot end for filament 3D printing, one solid, main axis Z. From bottom to top: nozzle cone, z=5 to z=9, radius growing linearly from 1 to 3; nozzle hexagon, z=9 to z=14, across flats 7, two flats
      perpendicular to X; heater block, box -8<=x<=12, -8<=y<=8, 14<=z<=26; heat break, cylinder radius BREAK_R, z=26 to z=30; heat sink, z=30 to z=56: core cylinder radius CORE_R plus N_FINS disc fins of radius FIN_R
      and thickness FIN_T, equally spaced so that the first starts at z=30 and the last ends at z=56; groove mount: radius 8 for z=56..62, radius 6 for z=62..68, radius 8 for z=68..72. Removed: filament
      channel radius FIL_R on the Z axis for z >= 8; melt cone from radius FIL_R at z=8 to radius ORIFICE_R at z=6.5; orifice radius ORIFICE_R below z=6.5; heater cartridge hole diameter HEATER_D parallel to Y through the whole
      block at x=7, z=20; blind thermistor hole diameter TH_D parallel to Y at x=-5, z=20 from the face y=-8 to y=0.""")
def _(P, X):
    x, y, z = X.T; r = np.hypot(x, y); n = P["N_FINS"]
    s = ((z >= 5) & (z <= 9) & (r <= 1 + (z - 5) / 2)) | ((z >= 9) & (z <= 14) & hexa(x, y, 7)) | ((x >= -8) & (x <= 12) & (np.abs(y) <= 8) & (z >= 14) & (z <= 26)) | ((r <= P["BREAK_R"]) & (z >= 26) & (z <= 30))
    s |= (r <= P["CORE_R"]) & (z >= 30) & (z <= 56)
    for i in range(n): z0 = 30 + i * (26 - P["FIN_T"]) / (n - 1); s |= (r <= P["FIN_R"]) & (z >= z0) & (z <= z0 + P["FIN_T"])
    s |= (r <= 8) & (((z >= 56) & (z <= 62)) | ((z >= 68) & (z <= 72))); s |= (r <= 6) & (z >= 62) & (z <= 68)
    s &= r > np.interp(z, [6.5, 8], [P["ORIFICE_R"], P["FIL_R"]])
    return s & (np.hypot(x - 7, z - 20) > P["HEATER_D"] / 2) & ~((np.hypot(x + 5, z - 20) <= P["TH_D"] / 2) & (y <= 0))
