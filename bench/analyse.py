"""Statistics, figures and LaTeX numbers. usage: analyse.py pre|full   (pre = repetition 1 of base and hard set only)"""
import glob, itertools, json, pathlib, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from tasks import TASKS, BASE, HARD
from tasks_asm import ASM
MODE = sys.argv[1]; HERE = pathlib.Path(__file__).parent; PAPER = HERE.parent / "paper"; OUT = PAPER / MODE; OUT.mkdir(parents=True, exist_ok=True)
TOOLS = ["cadquery", "build123d", "freecad", "solidcraft", "openscad", "xyzcadrs"]
LAB = dict(cadquery="CadQuery", build123d="build123d", freecad="FreeCAD", solidcraft="SolidCraft", openscad="OpenSCAD", xyzcadrs="xyzcadrs")
MODELS = ["haiku", "sonnet", "opus"]; MLAB = dict(haiku="Haiku 5.5", sonnet="Sonnet 5.6", opus="Opus 5.6")
FUNC = ["gear", "bolt", "knob", "vase", "gyroid", "trefoil", "wing"]; FEAT = [n for n in BASE if n not in FUNC]
SETS = {"base": list(BASE), "hard": list(HARD), "asm": list(ASM)}
rng = np.random.default_rng(20261223)
R = [json.loads(l) for f in sorted(glob.glob(str(HERE / "results/*.jsonl"))) for l in open(f)]
if MODE == "pre": R = [r for r in R if r["rep"] == 1 and r["domain"] != "assembly" and r["model"] in MODELS]
LOCAL = [r for r in R if r["model"] not in MODELS]; R = [r for r in R if r["model"] in MODELS]
for r in R + LOCAL:
    r["set"] = "asm" if r["domain"] == "assembly" else "hard" if r["task"] in HARD else "base"
    r["solved"] = float(bool(r["final"].get("solved"))); r["robust"] = float(bool(r["solved"] and r["edit"] and r["edit"].get("solved"))); r["mesh"] = float(bool(r["rounds"][-1]["ok"]))
    r["first"] = float(bool(r["rounds"][0]["ok"] and r["solved"] and len(r["rounds"]) == 1)); r["parts"] = r["final"]["n_ok"] / r["final"]["n"] if r["set"] == "asm" else r["solved"]
def tab(key, names, models=MODELS):
    """tool x task, mean over repetitions, then over models"""
    A = np.full((len(models), len(TOOLS), len(names)), np.nan); I = {}
    for r in R: I.setdefault((r["model"], r["tool"], r["task"]), []).append(r[key])
    for i, m in enumerate(models):
        for j, t in enumerate(TOOLS):
            for k, n in enumerate(names):
                if (m, t, n) in I: A[i, j, k] = np.mean(I[m, t, n])
    return np.nanmean(A, 0)
def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; b = x[rng.integers(0, len(x), (10000, len(x)))].mean(1); return [float(x.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
def flip(d):
    d = np.asarray(d, float); d = d[~np.isnan(d)]; n = len(d); s = np.array(list(itertools.product([-1, 1], repeat=n))) if n <= 14 else rng.choice([-1, 1], (40000, n)); v = np.abs(s @ d) >= abs(d.sum()) - 1e-9
    return float(v.mean() if n <= 14 else (1 + v.sum()) / (1 + len(v)))
def holm(p):
    o = np.argsort(p); out = np.empty(len(p)); run = 0
    for i, k in enumerate(o): run = max(run, (len(p) - i) * p[k]); out[k] = min(1, run)
    return out.tolist()
have = [s for s in SETS if any(r["set"] == s for r in R)]; S = dict(mode=MODE, n={s: sum(r["set"] == s for r in R) for s in SETS}, calls=sum(len(r["rounds"]) for r in R), cost=sum(r["cost"] for r in R), model_ids=sorted({r["model_id"] for r in R}), reps={f"{m}/{s}": sorted({r["rep"] for r in R if r["model"] == m and r["set"] == s}) for m in MODELS for s in have})
S["tools"] = {t: {} for t in TOOLS}; T = {}
for s in have:
    for key in ("solved", "robust", "first", "mesh", "parts"):
        T[s, key] = A = tab(key, SETS[s])
        for j, t in enumerate(TOOLS): S["tools"][t][f"{s}_{key}"] = ci(A[j])
for key in ("solved", "robust"):
    A = T["base", key]
    for lab, sub in (("func", FUNC), ("feat", FEAT)):
        ix = [BASE.index(n) for n in sub]
        for j, t in enumerate(TOOLS): S["tools"][t][f"{lab}_{key}"] = ci(A[j, ix])
A = np.concatenate([T[s, "robust"] for s in have], 1); S["pooled_names"] = [n for s in have for n in SETS[s]]
for j, t in enumerate(TOOLS):
    rows = [r for r in R if r["tool"] == t]; S["tools"][t].update(all_robust=ci(A[j]), tokens=float(np.median([r["out_tokens"] for r in rows])), secs=float(np.median([r["rounds"][-1]["secs"] for r in rows])), usd_per_robust=sum(r["cost"] for r in rows) / max(1, sum(r["robust"] for r in rows)), repaired=float(np.mean([len(r["rounds"]) > 1 for r in rows])), timeouts=sum("TIMEOUT" in r["rounds"][-1]["log"] for r in rows), nomesh=sum(not r["mesh"] for r in rows), wrong=sum(bool(r["mesh"] and not r["solved"]) for r in rows), editfail=sum(bool(r["solved"] and not r["robust"]) for r in rows), n=len(rows))
pr = list(itertools.combinations(range(6), 2)); p = [flip(A[a] - A[b]) for a, b in pr]; h = holm(np.array(p)); S["pairs"] = {f"{TOOLS[a]}-{TOOLS[b]}": dict(diff=float(np.nanmean(A[a] - A[b])), p=p[i], holm=h[i]) for i, (a, b) in enumerate(pr)}
xj = 5; ix = [BASE.index(n) for n in FUNC]; B = T["base", "solved"][:, ix]; S["H1"] = dict(xyz=float(B[xj].mean()), others={TOOLS[j]: [float(B[j].mean()), flip(B[xj] - B[j])] for j in range(5)}); ix = [BASE.index(n) for n in FEAT]; B = T["base", "solved"][:, ix].mean(1); S["H2"] = [float(B.min()), float(B.max())]
S["models"] = {m: {f"{s}_{k}": ci(np.nanmean(tab(k, SETS[s], [m]), 0)) for s in have for k in ("solved", "robust")} | dict(cost=float(np.mean([r["cost"] for r in R if r["model"] == m]))) for m in MODELS}
S["tm"] = {f"{t}/{m}": {s: float(np.nanmean(tab("robust", SETS[s], [m])[j])) for s in have} for j, t in enumerate(TOOLS) for m in MODELS}
S["task"] = {n: {t: [float(T[s, "robust"][j, k]), sum(r["robust"] for r in R if r["task"] == n and r["tool"] == t), sum(r["task"] == n and r["tool"] == t for r in R)] for j, t in enumerate(TOOLS)} for s in have for k, n in enumerate(SETS[s])}
if LOCAL: S["local"] = {t: [int(sum(r[k] for r in LOCAL if r["tool"] == t)) for k in ("mesh", "solved")] + [sum(r["tool"] == t for r in LOCAL)] for t in TOOLS}
json.dump(S, open(OUT / "stats.json", "w"), indent=1)
# ---- figures
INK, MUTE, GRID = "#191919", "#666666", "#e7e7e7"; BLUE, ORANGE = "#257de0", "#f47230"; SEQ = LinearSegmentedColormap.from_list("b", ["#f3f8fe", "#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"], "font.size": 7, "axes.edgecolor": MUTE, "axes.linewidth": .5, "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTE, "ytick.color": INK, "xtick.major.width": .5, "ytick.major.width": 0, "pdf.fonttype": 42, "savefig.dpi": 250})
TIT = dict(base=f"Simple parts ({len(BASE)})", hard=f"Demanding parts ({len(HARD)})", asm=f"Assemblies ({len(ASM)})"); y = np.arange(6)[::-1]
fig, ax = plt.subplots(1, len(have) + 1, figsize=(7.2, 2.3), sharey=True, gridspec_kw=dict(wspace=.13))
for a, s in zip(ax, have):
    for key, l, c, o in (("solved", "solved", BLUE, .15), ("robust", "solved and edit-robust", ORANGE, -.15)):
        v = np.array([S["tools"][t][f"{s}_{key}"] for t in TOOLS]) * 100; a.hlines(y + o, v[:, 1], v[:, 2], color=c, lw=1.3, alpha=.5); a.plot(v[:, 0], y + o, "o", ms=5, color=c, mec="white", mew=.8, label=l, clip_on=False, zorder=3)
    a.set_xlim(0, 103); a.set_ylim(-.6, 5.6); a.grid(axis="x", color=GRID, lw=.5); a.set_axisbelow(True); a.set_title(TIT[s], fontsize=7.5); a.set_xlabel("programs (%)")
    for q in ("top", "right", "left"): a.spines[q].set_visible(False)
ax[0].set_yticks(y, [LAB[t] for t in TOOLS]); ax[0].legend(loc="upper left", bbox_to_anchor=(-.1, -.2), frameon=False, ncol=2, handletextpad=.1)
a = ax[-1]; q = [s for s in have if s != "base"]; M = np.array([[np.mean([S["tm"][f"{t}/{m}"][s] for s in q]) for m in MODELS] for t in TOOLS]) * 100; a.imshow(M[::1], cmap=SEQ, vmin=0, vmax=100, aspect="auto", extent=(-.5, 2.5, -.5, 5.5))
for i in range(6):
    for j in range(3): a.text(j, y[i], f"{M[i, j]:.0f}", ha="center", va="center", color="white" if M[i, j] > 55 else INK)
a.set_xticks(range(3), ["Haiku", "Sonnet", "Opus"]); a.tick_params(length=0); a.set_title("Edit-robust by model (%)", fontsize=7.5); a.set_xlabel("+".join(dict(hard="demanding", asm="assemblies")[s] for s in q))
for v in (.5, 1.5): a.axvline(v, color="white", lw=1.5)
for v in np.arange(.5, 5): a.axhline(v, color="white", lw=1.5)
for v in a.spines.values(): v.set_visible(False)
for a, l in zip(ax, "abcd"): a.text(0, 1.1, l, transform=a.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="left")
fig.savefig(OUT / "fig_rates.pdf", bbox_inches="tight"); fig.savefig(OUT / "fig_rates.png", bbox_inches="tight"); plt.close(fig)
names = [n for s in have[::-1] for n in sorted(SETS[s], key=lambda n: np.mean([S["task"][n][t][0] for t in TOOLS]))]; H = np.array([[S["task"][n][t][0] for t in TOOLS] for n in names]) * 100
fig, a = plt.subplots(figsize=(4.4, .19 * len(names) + .4)); a.imshow(H, cmap=SEQ, vmin=0, vmax=100, aspect="auto")
for i in range(len(names)):
    for j in range(6):
        k = S["task"][names[i]][TOOLS[j]]; a.text(j, i, f"{int(k[1])}/{k[2]}", ha="center", va="center", color="white" if H[i, j] > 55 else INK, fontsize=6.3)
a.set_xticks(range(6), [LAB[t] for t in TOOLS]); a.xaxis.tick_top(); a.tick_params(length=0); a.set_yticks(range(len(names)), [n.replace("_", " ") + (" *" if n in FUNC else "") for n in names]); c = 0
for i in range(1, len(names)): a.axhline(i - .5, color="white", lw=1)
for j in range(1, 6): a.axvline(j - .5, color="white", lw=1)
for s in have[::-1]: a.text(5.65, c + (len(SETS[s]) - 1) / 2, TIT[s].split(" (")[0], va="center", rotation=270, color=MUTE); c += len(SETS[s]); a.axhline(c - .5, color="white", lw=4)
for v in a.spines.values(): v.set_visible(False)
fig.savefig(OUT / "fig_tasks.pdf", bbox_inches="tight"); fig.savefig(OUT / "fig_tasks.png", bbox_inches="tight"); plt.close(fig)
# ---- LaTeX
pc = lambda v: f"{100 * v:.0f}"; C3 = lambda v: f"{pc(v[0])} ({pc(v[1])}--{pc(v[2])})"
L = [rf"\newcommand{{\N{s}}}{{{S['n'][s]}}}" for s in SETS] + [rf"\newcommand{{\Nall}}{{{len(R)}}}", rf"\newcommand{{\Ncalls}}{{{S['calls']}}}", rf"\newcommand{{\Cost}}{{{S['cost']:.0f}}}"]; K = dict(cadquery="Cq", build123d="Bd", freecad="Fc", solidcraft="Sc", openscad="Os", xyzcadrs="Xy")
for t in TOOLS:
    for s in have + ["func", "feat", "all"]:
        for k in ("solved", "robust"):
            if f"{s}_{k}" in S["tools"][t]: L.append(rf"\newcommand{{\{K[t]}{s}{k}}}{{{pc(S['tools'][t][f'{s}_{k}'][0])}}}")
for m in MODELS:
    for s in have: L.append(rf"\newcommand{{\{m}{s}robust}}{{{pc(S['models'][m][f'{s}_robust'][0])}}}")
occ = [r for r in R if r["set"] != "asm" and r["tool"] in TOOLS[:3] and r["mesh"] and not r["solved"]]; S["silent"] = [sum("VALID True" in r["rounds"][-1]["log"] for r in occ), len(occ)]
n1 = [r for r in R if r["set"] != "asm"]; L += [rf"\newcommand{{\SilentV}}{{{S['silent'][0]}}}", rf"\newcommand{{\SilentN}}{{{S['silent'][1]}}}", rf"\newcommand{{\MinHolm}}{{{min(v['holm'] for v in S['pairs'].values()):.2f}}}", rf"\newcommand{{\FailSix}}{{{sum(1 - r['robust'] for r in n1 if r['task'] in ('gyroid', 'heat_exchanger', 'extrusion_screw', 'bolt', 'vase')):.0f}}}", rf"\newcommand{{\FailAll}}{{{sum(1 - r['robust'] for r in n1):.0f}}}"]
json.dump(S, open(OUT / "stats.json", "w"), indent=1)
(OUT / "numbers.tex").write_text("\n".join(L) + "\n")
rows = []
for t in TOOLS: v = S["tools"][t]; rows.append(" & ".join([LAB[t]] + [C3(v[f"{s}_robust"]) for s in have] + [str(v["nomesh"]), str(v["wrong"]), str(v["editfail"]), f"{v['tokens']:.0f}", f"{v['secs']:.0f}"]) + r" \\")
(OUT / "table_tools.tex").write_text("\n".join(rows) + "\n")
for k in ("n", "calls", "cost", "reps", "H1", "H2", "models"): print(k, json.dumps(S[k])[:900])
for t in TOOLS: print(t, {k: [round(100 * x) for x in v] if isinstance(v, list) else round(v, 3) for k, v in S["tools"][t].items() if "first" not in k and "mesh" not in k or k == "nomesh"})
print({k: (round(v["diff"], 2), round(v["holm"], 3)) for k, v in S["pairs"].items()})
