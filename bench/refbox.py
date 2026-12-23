"""Compute reference boxes of the named tasks and print them as JSON lines."""
import sys, json, grade
for n in sys.argv[1:]:
    for e in (False, True):
        k = tuple(sorted(grade.params(n, e).items())); print(json.dumps([json.dumps([n, k]), [v.tolist() for v in grade._ref_compute(n, k)]]), flush=True)
