"""No task constant may share its name with an export of a library that programs import with *."""
import build123d, math, tasks, tasks_asm
c = {k for T in list(tasks.TASKS.values()) + list(tasks_asm.ASM.values()) for k in T["params"]}; bad = c & set(vars(build123d)) & set(getattr(build123d, "__all__", dir(build123d)))
print("constants", len(c), "clashes", sorted(bad)); raise SystemExit(bool(bad))
