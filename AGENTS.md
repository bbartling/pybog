# Agent instructions (PyBog)

For a technician requesting a wiresheet, follow [the Windows build workflow](docs/agent-build.md). For optional Niagara validation, read [station-parse-check.md](docs/station-parse-check.md) and ask the human before any live import.
Primary API and workflow rules for coding agents live in **`context/kitControlIntrol.txt`** and **`docs/ai-agent-workflow.md`**.

## Default workflow (mandatory)

1. **Always first:** Modelica CDL (`.mo`) + `pybog build` (requirements / check model when used).
2. **Revising a `.bog`:** keep iterating in CDL—prefer exact/approximate-mapped blocks, change structure; read DevNote / fidelity before edits.
3. **Fallback:** use the host Python package (`pip install pybog`) and hand-wired `BogFolderBuilder` Python only when (a) no Docker environment is available, (b) the human asks for a small revision that is not worth a full Modelica rebuild, such as renaming a point or changing a setpoint, or (c) repeated CDL revisions still fail or the logic cannot be expressed in CDL. Tell the human which case applies and the tradeoff: the change is not compiled or simulated against the Modelica source and is not traceable to it.

The Python builder stays for tests, the CDL importer, and maintainer examples—not step one for HVAC sequences.

The pinned OpenModelica, library, and modelica-json environment is [`docs/toolchain.md`](docs/toolchain.md). A toolchain smoke pass is not Niagara validation.

Engineering builds start from Modelica CDL. Inspect the local environment first (`pybog doctor`, or `toolchain/windows/Test-PyBogEnvironment.ps1`). Author a reviewable `.mo` sequence and an independent requirement file. Then run `pybog build` with `--requirements` and `--check-model`. The build records OpenModelica syntax, `translateModel` compilation, CDL validation, the requirement trace, CXF export, and offline archive checks as separate stages. `checkModel` is not compilation, and a commissioning-policy export is not commissioning approval. A failed build keeps diagnostics and does not publish a `.bog`. Run every `pybog` command, including small revisions, inside the pinned toolchain container (`docker run --rm -v "$PWD:/work" -w /work ghcr.io/bbartling/pybog-toolchain:latest pybog ...`). For reproducible work such as benchmarks and releases, use the digest in `pybog-toolchain.json` instead of `latest`. Windows launchers are in [`toolchain/windows`](toolchain/windows). Niagara stays on the Windows host. BogCheck decode is not station runtime. Ask before any live station check. If a requested sequence has no qualified Niagara mapping, keep it as a Modelica simulation result and do not present a `.bog` as qualified.

**Niagara export goal:** Read [`docs/kitcontrol/glossary.md`](docs/kitcontrol/glossary.md) and [`docs/kitcontrol/index.md`](docs/kitcontrol/index.md) (published at https://bbartling.github.io/pybog/kitcontrol/). Prefer CDL blocks with **exact** or **approximate** stock kitControl mappings. Avoid **simulation-only** classes (coverage table: *offline only*; for example `Reals.IntegratorWithReset`, `Logical.TimerAccumulating`, `Logical.Toggle`, `Logical.Proof`) when the human asked for a deployable wiresheet—those blocks run in Modelica/pybog simulation but have **no** stock Niagara equivalent on **any** station (laptop/soft station or JACE). Do not say “offline block” to humans without that distinction. After `pybog build`, repeat **approximate** and **simulation-only** classes using glossary wording (build fidelity summary + DevNote).

**Revising an existing `.bog` in chat:** Read the wire-sheet **DevNote** text block first. To refresh detail, re-run `pybog convert` / `pybog build` on the source CXF or CDL-JSON and inspect `export_diagnostics` (or the commissioning error list). Tell the human which blocks are approximate or simulation-only before proposing logic changes.

**Validating `.bog` files (required reading after generating archives):** [`docs/station-parse-check.md`](docs/station-parse-check.md) — validation ladder and **optional live station parse check** (human conversation only). BogCheck / headless decode: [`https://bbartling.github.io/pybog/build-verification.html`](https://bbartling.github.io/pybog/build-verification.html).

## Archive handles and multi-file import

- Each component gets a station-wide handle (`h:` ord in links). If several `.bog` files will live in **one** station folder, handles must be **unique across all of them** (use `BogFolderBuilder(..., handle_base=index * 0x1000)` or a single combined archive such as `examples/station_checks/bogs/station_checks_all.bog`).
- Reusing `h:1`…`h:N` in every file causes links to resolve to **other files' components** after multi-import. Symptoms: `Unlike declaring types`, `ClassCastException`, `Source slot does not exist` at link activation.

## Links and verification

- Every `add_link` must pass slot-name validation and type compatibility via `bog_builder.type_maps`. Use `strict_link_validation=True` on builders meant for station deployment packs; pass `converter_type=` when bridging StatusBoolean ↔ StatusNumeric intentionally.
- **BogCheck PASS** (and `bog_inspect` clean) means the archive **decodes** under `nre`; it is **not** proof the logic **runs** on a station.
- A `.bog` is **station-verified** only after the optional live parse check in [station-parse-check.md](docs/station-parse-check.md) passes on a **human-named throwaway** station (zero link-activation failure strings). If the human has no Workbench, mark the check **unavailable**, not failed.
- After generating bogs, **ask** the human if they want that live check; use the prompt template in `station-parse-check.md`. Never start or save into a station without explicit consent and a confirmed disposable station name.

## Owner-confirmed kitControl semantics (station)

- **`kitControl:LoopPoint.resetIntegral`** is an **action** slot (`<a n="resetIntegral" f="L"/>`), not a data input. Link boolean sources to `resetIntegral`, not `reset`.
- **`kitControl:NumericSelect`**: `select` value **N** picks the **Nth letter input** (`1` → `inA`, `2` → `inB`, …). Owner confirmed on station.
- **`kitControl:Counter`**: the **`clear`** action resets the count to **0** (not a slot named `reset`). Owner confirmed on station.
- **`kitControl:LoopPoint` gains, action and limits.** Owner station check of `examples/station_checks` `pid_scaling` on a Niagara 4.15 bench station. Times were counted by hand and are approximate.
  - Setup: two LoopPoints with SP 15, Proportional Constant 1.000, Derivative Constant 0, Bias 0, Minimum Output 0, Maximum Output 100, Execute Time 0.5 s, Loop Action Direct. Loop A had Integral Constant 0.017 (pybog's former `k / Ti` for CDL `k = 1`, `Ti = 60 s`); loop B, the reference, had 1.000.
  - Readings: with CV 10, A 0.0 and B 0.0. With CV 20, A 5.0 and B 7.0 at about 30 s, and A 5.1 and B 9.6 at about 60 s.
  - **Proportional Constant** is output units per unit of error, with no percent-of-span scaling (1 x 5 = 5 at once). For a CDL PID write `proportionalConstant = k / r`.
  - **Integral Constant** is in repeats per minute: B gained about 5 per minute (Kp x error x Ki = 5 x 1), A about 0.085 (5 x 0.017). For CDL `Ti` in seconds write `integralConstant = 60 / Ti`, never `1 / Ti` or `k / Ti`; Kp already multiplies the integral term.
  - **Loop Action**: a LoopPoint with no `loopAction` value is **Direct**. Its output rises when CV is above SP (cooling) and sits at Minimum Output when CV is below. CDL `reverseActing = true` (the default, heating) is `loopAction = reverse`; `reverseActing = false` is Direct.
  - **Output limits**: a LoopPoint with none written runs 0 to 100. Write CDL `yMin` / `yMax` to `minimumOutput` / `maximumOutput` unscaled (0 to 1 by default), so `out` stays in the units the CDL blocks downstream use.
  - Station-checked 2026-12-12: reverse action and written output limits on regenerated `pid_scaling` / `pid_reset`. Station-checked 2026-12-13: unsaturated gain 2 (`pid_k_not_1`) tracked a hand loop with `KI = 60/Ti`. Stock PI may pass `commissioning`. Still blocked: active derivative (`PD`/`PID`) and `PIDWithReset` reset-to-`y_reset`.

## Do not

- Use anything but public kitControl documentation, Workbench-saved sample bogs, black-box BogCheck results and owner station checks of pybog-generated bogs (documented results) as a source for Niagara behavior.
- Put anything that identifies a deployment or a sponsor (site names, hostnames, addresses) in generated archives or docs.