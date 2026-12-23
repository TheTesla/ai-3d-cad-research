# Which CAD tool should an AI write for?

A controlled comparison of CadQuery, build123d, FreeCAD, SolidCraft, OpenSCAD and xyzcadrs/fuzzyometry for CAD programs written by language models.

**Status: preliminary.** One repetition of 18 simple and 9 demanding parts is complete. More repetitions and three assemblies (helical gearbox, planetary stage, cycloidal drive) are running.

| Path | Content |
|---|---|
| `paper/ai-cad-paper-vorab.pdf` | preliminary paper |
| `gallery/` | pictures of the results: grey = target, blue = solved, orange = wrong |
| `bench/PROTOCOL.md` | protocol with every later change and corrected error |
| `bench/tasks*.py` | tasks with analytic ground truth |
| `bench/results/` | all generated programs, logs and grades |

Set `CADBENCH_SP` to a working directory that contains the tools before running `bench/gen.py`.

**Disclosure.** Experiment, analysis and text were produced by an AI system (Claude Opus 5.6), which is also one of the tested models. The commissioning author develops xyzcad, xyzcadrs and fuzzyometry. No licence has been chosen yet.
