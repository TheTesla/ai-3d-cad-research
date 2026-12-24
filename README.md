# Which CAD tool should an AI write for?

A controlled comparison of CadQuery, build123d, FreeCAD, SolidCraft, OpenSCAD and xyzcadrs/fuzzyometry for CAD programs written by language models.

**Status: complete.** 972 programs: 18 simple parts (one repetition), 9 demanding parts and 3 assemblies (three repetitions each), six tools, three models.

| Edit-robust (%) | Simple | Demanding | Assemblies | Single parts, strict tolerance* |
|---|---|---|---|---|
| CadQuery | 89 | 83 | 93 | 84 |
| build123d | 87 | 81 | 96 | 83 |
| FreeCAD | 87 | 81 | 96 | 85 |
| SolidCraft | 85 | 88 | 74 | 84 |
| OpenSCAD | 98 | 91 | 96 | 92 |
| xyzcadrs | 100 | 100 | 100 | 80 |

A small local model (Qwen2.5-Coder 3B, 36 further programs, one attempt each) solved none of six simple parts with any tool.

*Correct before the edit, limits about twice as strict. The differences come from few shapes; the task wording favours the implicit tool. Read the limitations in the paper.

| Path | Content |
|---|---|
| `paper/ai-cad-paper.pdf` | the paper |
| `paper/ai-cad-paper-vorab.pdf` | earlier preliminary version (one repetition, no assemblies) |
| `gallery/` | pictures of the results: grey = target, blue = solved, orange = wrong |
| `bench/PROTOCOL.md` | protocol with every later change and corrected error |
| `bench/tasks*.py` | tasks with analytic ground truth |
| `bench/results/` | all generated programs, logs and grades |

Set `CADBENCH_SP` to a working directory that contains the tools before running `bench/gen.py`.

**Disclosure.** Experiment, analysis and text were produced by an AI system (Claude Opus 5.6), which is also one of the tested models. The person who commissioned the study develops xyzcad, xyzcadrs and fuzzyometry.

**Licence.** Code and generated programs (`bench/`): MIT, see `LICENSE`. Paper, figures and images (`paper/`, `gallery/`): CC BY 4.0, see `LICENSE-CC-BY-4.0.txt`.
