"""Generate programs with one model, execute, repair on failure (max 2 rounds), grade, apply the parameter edit, grade again.
usage: gen.py MODEL REP WORKERS TOOLS(comma) TASKS(comma|all) BUDGET_USD"""
import json, os, re, subprocess, sys, time, pathlib, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
import run_cad, grade, asm
from asm import ASM
model, rep, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
tools = sys.argv[4].split(","); names = list(ASM) if sys.argv[5] == "all" else sys.argv[5].split(","); budget = float(sys.argv[6])
RES = pathlib.Path(os.environ.get("CADBENCH_OUT", pathlib.Path(__file__).parent / "results")); RES.mkdir(exist_ok=True)
out = RES / f"{model.replace(':','_')}_asm{rep}.jsonl"; lock = threading.Lock(); spent = [0.0]
done = set()
if out.exists():
    for l in open(out): r = json.loads(l); done.add((r["tool"], r["task"])); spent[0] += r["cost"]
def user(n):
    T = ASM[n]; return "Constants:\n" + "\n".join(f"{k} = {v}" for k, v in T["params"].items()) + "\n\nPart names: " + ", ".join(T["parts"]) + "\n\nAssembly:\n" + T["spec"]
def ask(sysm, prompt):
    if ":" in model:
        b = json.dumps(dict(model=model, stream=False, system=sysm, prompt=prompt, options=dict(num_ctx=8192, num_predict=2500, temperature=0.2, seed=rep))).encode()
        r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", b, {"Content-Type": "application/json"}), timeout=400))
        return r["response"], 0.0, r.get("eval_count", 0), model
    for k in range(4):
        p = subprocess.run(["claude", "-p", "--model", model, "--effort", "medium", "--tools", "", "--system-prompt", sysm, "--output-format", "json", "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config"],
                           input=prompt, capture_output=True, text=True, timeout=600, cwd="/work/cadbench/t")
        try:
            r = json.loads(p.stdout)
            if not r.get("is_error"): return r["result"], r["total_cost_usd"], r["usage"]["output_tokens"], ",".join(r["modelUsage"])
        except ValueError: pass
        time.sleep(8 * (k + 1))
    raise RuntimeError("model call failed: " + (p.stdout + p.stderr)[-300:])
def code_of(t):
    m = re.findall(r"```[a-zA-Z0-9_+-]*\n(.*?)```", t, re.S); return max(m, key=len) if m else t
def job(a):
    tool, n = a
    if (tool, n) in done or spent[0] > budget: return
    try:
        wd = f"{run_cad.SP}/work/{model}_asm{rep}/{tool}/{n}"; sysm = asm.system(tool); prompt = user(n); cost = tok = 0; rounds = []
        for k in range(3):
            txt, c, o, mid = ask(sysm, prompt); cost += c; tok += o; code = code_of(txt)
            r = asm.run(tool, code, f"{wd}/{k}", n); g = asm.score(n, f"{wd}/{k}", r["have"])
            rounds.append(dict(code=code, ok=r["ok"], have=r["have"], secs=r["secs"], step=r["step"], log=r["log"][-2500:], grade=g))
            if r["ok"]: break
            prompt = user(n) + f"\n\nYour previous program:\n```\n{code}\n```\nThese parts gave no usable solid: {', '.join(p for p in ASM[n]['parts'] if p not in r['have'])}. Output of the run (end):\n{r['log'][-1800:]}\n\nReturn the complete corrected program."
        ed = None
        if g["solved"]:
            c2 = run_cad.set_param(code, *ASM[n]["edit"])
            if c2 is None: ed = dict(solved=False, err="constant not found")
            else: r2 = asm.run(tool, c2, f"{wd}/edit", n); ed = asm.score(n, f"{wd}/edit", r2["have"], True); ed["log"] = r2["log"][-500:]
        rec = dict(model=model, model_id=mid, rep=rep, tool=tool, task=n, domain="assembly", cost=cost, out_tokens=tok, rounds=rounds, final=g, edit=ed)
        with lock:
            spent[0] += cost; open(out, "a").write(json.dumps(rec) + "\n")
            print(f"{tool:10s} {n:16s} rounds {len(rounds)} parts {g['n_ok']}/{g['n']} fits {g['fits']} solved {g['solved']} edit {ed and ed['solved']} ${spent[0]:.2f}", flush=True)
    except Exception as e: print("ERR", tool, n, repr(e)[:300], flush=True)
with ThreadPoolExecutor(workers) as ex: list(ex.map(job, [(t, n) for n in names for t in tools]))
print("DONE", spent[0])
