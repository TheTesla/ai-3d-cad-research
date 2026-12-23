"""Reference images of the hard set plus a connectivity check (solid pieces / closed air pockets). usage: refsheet.py task out.png"""
import sys; n, out = sys.argv[1:3]; sys.argv = ["x", "0"]
import numpy as np, gallery, grade; from scipy.ndimage import label; from PIL import ImageDraw
from tasks import TASKS
lo, hi = grade.ref_bbox(n); h = (hi - lo).max() / 200; ax = [np.arange(lo[i] - 2 * h, hi[i] + 2 * h, h) for i in range(3)]
G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); F = G.reshape(-1, 3); o = np.concatenate([TASKS[n]["occ"](grade.params(n), F[k:k + 50000]) for k in range(0, len(F), 50000)]).reshape(G.shape[:3])
s, a = label(o)[1], label(~o); c = np.bincount(a[0].ravel())[1:]
print(n, "solid pieces", s, "air regions", a[1], "largest", sorted(c)[::-1][:4], flush=True)
V = dict(pump_impeller=(.6, -.8, 1.4), turbine=(.8, -1, 1.2), wind_rotor=(.4, -.9, 1.3), extrusion_screw=(1, -.6, .5), robot_arm=(.9, -1.4, .7), tool_changer=(.5, -1, 1.3))
im = gallery.shot(gallery.refmesh(n), lo, hi, V.get(n, (1, -1.2, .8)), (.62, .62, .62)); ImageDraw.Draw(im).text((8, 6), n, fill="black", font=gallery.bold); im.save(out)
