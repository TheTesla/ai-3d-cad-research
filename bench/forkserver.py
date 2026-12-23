"""Runs inside the sandbox: import one CAD library once, then fork a child per job. argv: tool, job directory"""
import os, sys, time, resource, traceback, signal
tool, q = sys.argv[1:3]
if tool == "cadquery": import cadquery
elif tool == "build123d": import build123d
elif tool == "xyzcadrs":
    import numba; from xyzcad import render; import fuzzyometry.bodies, fuzzyometry.combinations, fuzzyometry.threads
elif tool == "solidcraft": import solidcraft
import numpy, math
CPU = int(sys.argv[3]) if len(sys.argv) > 3 else 120
kids = {}
open(f"{q}/ready", "w").close(); last = time.time()
while time.time() - last < 1200:
    for f in sorted(os.listdir(q)):
        if not f.endswith(".job"): continue
        try: os.rename(f"{q}/{f}", f"{q}/{f[:-4]}.run")
        except OSError: continue
        wd = open(f"{q}/{f[:-4]}.run").read().strip(); last = time.time(); pid = os.fork()
        if pid == 0:
            os.setsid(); fd = os.open(f"{wd}/log.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC); os.dup2(fd, 1); os.dup2(fd, 2); os.chdir(wd)
            resource.setrlimit(resource.RLIMIT_CPU, (CPU, CPU + 2)); resource.setrlimit(resource.RLIMIT_AS, (12 << 30, 12 << 30)); rc = 0
            try: exec(compile(open("part.py").read(), "part.py", "exec"), {"__name__": "__main__"})
            except BaseException: traceback.print_exc(); rc = 1
            sys.stdout.flush(); sys.stderr.flush(); os._exit(rc)
        kids[pid] = (f[:-4], wd, time.time())
    for pid, (j, wd, t0) in list(kids.items()):
        p, st = os.waitpid(pid, os.WNOHANG)
        if p == 0 and time.time() - t0 > 900: os.killpg(pid, signal.SIGKILL); continue
        if p:
            try: os.killpg(pid, signal.SIGKILL)
            except OSError: pass
            if os.WIFSIGNALED(st):
                s = os.WTERMSIG(st); open(f"{wd}/log.txt", "a").write("\nTIMEOUT: CPU limit exceeded\n" if s in (signal.SIGXCPU, signal.SIGKILL) else f"\nCRASH: signal {s}\n")
            open(f"{q}/{j}.done", "w").close(); del kids[pid]
    time.sleep(0.05)
