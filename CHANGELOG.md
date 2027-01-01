# Changelog

All notable changes to pybog are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Fixed

- Restored the Claude logo and the Claude-runs-PyBog scene, and the scene showing Gemini, Codex, ChatGPT and Grok, in the README animation. The animation is now `docs/media/pybog-flow-v5.gif` and still ends with the Bens Software Solutions LLC closing card; the v4 GIF is removed.

### Changed

- README flow GIF is now `docs/media/pybog-flow-v4.gif` with a closing card for Bens Software Solutions LLC; `tools/make_readme_gif.py` renders it, and the v3 GIF is removed.

### Removed

- `archive/`, `pilot/` (Windows and exhaust-fan bench ZIPs), `docs/bench-pilot.md`, `docs/pilot-agent.md`, and the Windows launchers CI workflow; release ZIP verification test.
- Exhaust-fan worked example assets (Modelica, CXF, CDL-JSON, requirements); smoke tests and docs use `ZoneCoolingThermostat` instead.
- AI Modelica bench **round 1** harness, tasks, submissions, and results under `research/ai-modelica-bench/` (round 2 retained; shared bench code lives under `round2/bench/`).
- `tools/wb_queue/massive_batch_inventory.json` (stale inventory).

### Changed

- AI Modelica benchmark consolidated into a single study directly under `research/ai-modelica-bench/`; report now explains the reference implementations and scoring in plain language.
- README and agent docs describe PyPI + pinned GHCR toolchain workflow for coding agents (no pilot download bundles).
- `docs/cxf-input.md` trimmed; examples use `ZoneCoolingThermostat` CXF fixtures.

## [0.4.1] - 2026-12-29

Engineering-review patch on 0.4.0. **`pybog build --delivery`** requires PASS on reference simulation and functional testing.

### Fixed

- **Workbench batch:** source inventory, duplicate-stem refusal, per-archive receipts ([#153](https://github.com/bbartling/pybog/pull/153), #125).
- **Timer normalization:** keep `Logical.Timer.y` distinct from bare boolean wiring ([#154](https://github.com/bbartling/pybog/pull/154), #124).
- **CDL flatten:** inclusive integer ``a:s:b`` step ranges in comprehensions ([#155](https://github.com/bbartling/pybog/pull/155), #133).
- **Functional testing:** resolve requirement trace columns from driver/controller metadata ([#151](https://github.com/bbartling/pybog/pull/151), #139).
- **AI Modelica bench:** reference trajectory cache keys hash reference block source ([#157](https://github.com/bbartling/pybog/pull/157)).

### Changed

- **`pybog build --delivery`:** exploratory builds stay labeled unverified until delivery gates pass ([#152](https://github.com/bbartling/pybog/pull/152), #138–#140).
- **CDL kitControl fidelity summary:** plain-language approximate and **simulation-only** classes (see `docs/kitcontrol/glossary.md`) using effective parameters from the validation report ([#156](https://github.com/bbartling/pybog/pull/156), #140).
- **Host toolchain:** `image_reference()` reads `pybog-toolchain.json` on the host; README status **beta** ([#158](https://github.com/bbartling/pybog/pull/158)).

### Added

- **Typed requirement outputs:** per-output `kind`/`type`, `unit`, `tolerance`, and unique `expected_key`; string outputs stay backward compatible ([#159](https://github.com/bbartling/pybog/pull/159), #139).

### Docs / research

- **AI Modelica/CDL benchmark Round 2:** official Buildings G36 ground-truth tasks, Grok contestant runs, and [`round2/REPORT.md`](research/ai-modelica-bench/README.md) ([#161](https://github.com/bbartling/pybog/pull/161)).

## [0.4.0] - 2026-12-28

### Modelica-first engineering

- Author HVAC sequences in Modelica CDL. Run OpenModelica checks, code generation, independent simulation cases, CDL validation, CXF translation and offline Niagara archive inspection.
- Use the prebuilt Linux compiler from GitHub Container Registry through Docker Desktop. The Windows launchers keep licensed Niagara on the host. Existing Python and CXF workflows remain available.
- Generate a standalone test pack with archive hashes, BogCheck sources, a human inspection guide and a Markdown feedback form.
- Unsupported controller mappings can stop export. A successful build does not certify Niagara behavior. Windows Docker Desktop, licensed decode and station operation still need field-independent bench verification.

## [0.3.1] - 2026-12-14

Documentation and commissioning guardrails from the 0.3.0 review.

### Changed

- **`commissioning` refuses flatten placeholders:** imports with non-empty `provenance.placeholders` raise `CommissioningExportError` (G36 sweep flatten and the one-class `python -m bog_builder.cdl.flatten` CLI both write this field). Closes #121.
- **Limiter bounds:** commissioning refuses non-finite `uMin` / `uMax`, not only `uMax < uMin`. Refs #122.
- **One-class flatten output** includes a `provenance` record (`placeholders`, `dropped_asserts`, `net_problems`, parameter source) so Assert and placeholder checks apply without running `tools/g36_official/sweep.py flatten`.

### Fixed

- CHANGELOG **#105:** second-pass flatten no longer double-wraps already-quoted ENUM literals (`'ENUM:…'`).
- CHANGELOG **#122** wording matches checks (required-parameter presence, Limiter ordering and finiteness, MultiSum `k`/`nin`, MatrixGain `K`, finite MultiplyByParameter `k`).
- **`https://bbartling.github.io/pybog/writing-cdl.html`:** Assert, placeholder, and commissioning guidance aligned with the importer.
- **`docs/builder-tutorial.md`:** removed reference to missing `media/src/wiresheet-subtract.png`.
- **`docs/kitcontrol/index.md`** and **`tools/wb_queue/`** usage examples no longer use maintainer-local absolute paths.

## [0.3.0] - 2026-12-14

Coverage release after 0.2.1. Of 132 elementary CDL classes, 127 are mapped (39 exact, 65 approximate, 23 offline-only). Five matrix classes stay unmapped and appear in no Guideline 36 sequence in this sweep. Of 180 flattened G36 sequences, 180 import, 144 save a stock archive, and 67 pass `commissioning`.

### Added

- README flow GIF (`docs/media/pybog-flow.gif`) shows a CDL hysteresis sequence converted to a Niagara Workbench wire sheet, with a close-up of its feedback loop. Links the [65-class tracker](docs/kitcontrol/index.md).
- `Integers.Change` offline lowering (`cdlSim:IntegerChange`) with `y` / `up` / `down` and `pre_u_start` (archive not stock-saveable).
- `Reals.MovingAverage` offline lowering (`cdlSim:MovingAverage`) over `delta`. The window is the integral of the value held during each step, so a step at the window edge is not included early.
- `Reals.MatrixGain` stock multiply-add rows for `y = K u` (exact; archive saveable).
- `Logical.TimerAccumulating` offline lowering (`cdlSim:TimerAccumulating`).
- `Integers.OnCounter` offline lowering (`cdlSim:OnCounter`).
- `Logical.Timer` elapsed-time output `y` via offline `cdlSim:Timer` when `y` is wired (passed-only stays stock `BooleanDelay`).
- `Logical.Toggle` offline lowering (`cdlSim:Toggle`).
- `Reals.Sources.Pulse` and `Integers.Sources.Pulse` offline lowering (`cdlSim:NumericPulseSource`).
- `Discrete.TriggeredMax`, `Discrete.TriggeredMovingMean`, `Integers.Sources.TimeTable`, and `Logical.Sources.TimeTable` offline lowerings. Multi-column integer and logical tables wire `y1`..`ynout`.
- `Reals.Sources.CalendarTime` offline multi-output calendar fields.
- `Integers.Stage` offline hysteretic stage count with holdDuration.
- `Utilities.SunRiseSet` offline next sunrise/sunset and sunUp.
- `Reals.Sort` offline sorted vector `y` and 1-based indices `yIdx` (nin ≤ 10).
- `Logical.VariablePulse` offline boolean pulse whose width follows `u`.
- `Logical.Proof` offline command/feedback lock-on/lock-off alarms.
- `Discrete.Sampler` as `SampleTrigger` (MultiVibrator + OneShot) into `NumericLatch`. Commissioning still refuses it.

### Changed

- **`BogFolderBuilder` folder names** must match Niagara-safe tokens: 0.2.1 accepted spaces, leading digits, hyphens, dots, non-ASCII, and empty strings; those now raise `ValueError`. `handle_base=-1` is rejected. CDL import rewrites a dotted sequence name into the root folder name with underscores (`Buildings.Controls.OBC.Foo.Bar` → `Buildings_Controls_OBC_Foo_Bar`). `pybog convert --handle-base` sets the starting ord. (#120)
- **PID import:** PI/PID with `Ti <= 0` raises `ValueError` under both export policies (0.2.1 exploratory saved it). An unsupported `controllerType` blocks `commissioning`. An inactive nonzero `Td` on the default PI no longer blocks. (#113)
- **`Logical.MultiAnd` with `nin=1`** imports (0.2.1 failed with a missing peer block). `commissioning` refuses a Boolean output wired into a Real input without an explicit conversion (0.2.1 saved it). (#129)
- **Flatten** stops double-wrapping ENUM literals that are already quoted when a composite block is flattened again (#89 / #105).
- Commissioning export refuses missing required CDL parameters that previously fell back silently (Hysteresis `uLow`/`uHigh`, TrueDelay `delayTime`, AddParameter `p`, Round `n`, Sources.Constant `k`, Limiter `uMin`/`uMax` presence and ordering, MultiSum `k`/`nin`, MatrixGain `K`, non-finite MultiplyByParameter `k`). (#122)
- Approximate-65 tracker: **32**/65 qualified · **10**/65 partial · **23**/65 open. `Logical.TrueDelay` station-qualified 2026-12-13 (cold-start + OneShot overlap). Offline stock compositions (conversions, integer compares, MultiAnd/Or/Nand/Nor, real limiter/round/switch/parameter, extractors) are locked in tests. Timing, psychrometrics, PID Td/`y_reset`, Ramp, Modulo, and Assert wait on Workbench or a product decision. Mapping kind stays `approximate`.
- `Logical.TrueDelay` with `delayOnInit=false` and a positive delay ORs `BooleanDelay` with a hold armed by a start-up OneShot. A true input at enable passes immediately; a later rise still waits. Station-checked 2026-12-13 (`true_delay_coldstart_bypass`). `delayOnInit=true` stays a single BooleanDelay. Both may pass `commissioning`.
- Stock PI (`Td = 0`, not PD/PID) may pass `commissioning`, including `k ≠ 1`. Unsaturated gain 2 tracked a hand loop with `KI = 60/Ti` on 2026-12-13 (`pid_k_not_1`). Derivative action still blocks. `PIDWithReset` still blocks: `ResetIntegral` clears to zero, not CDL `y_reset`.
- `Utilities.Assert` blocks `commissioning` when the import document still lists Assert blocks or records them in flatten `provenance.dropped_asserts`. The G36 `tools/g36_official/sweep.py flatten` step attaches that provenance; the one-class `python -m bog_builder.cdl.flatten` CLI writes flat CDL-JSON only.
- `Routing.BooleanSelect` select index 1 is `inA` (station-checked). `BooleanExtractor` may pass `commissioning`.
- OBC pin is `28d8338`.

### Still limited

- Unmapped: `Reals.MatrixMin`, `Reals.MatrixMax`, `Routing.BooleanVectorReplicator`, `Routing.IntegerVectorReplicator`, `Routing.RealVectorReplicator`.
- Commissioning still refuses derivative `Td`, `PIDWithReset` trigger/`y_reset`, sequences that still list `Utilities.Assert` (or `provenance.dropped_asserts` from G36 sweep flatten), `TrueFalseHold` start-up hold, `Ramp` restart, `Modulo` sign, `UnitDelay` / `FirstOrderHold`, and the sampler family until those station cases are recorded.
- **#121 — flatten placeholders (0.3.0):** sweep flatten recorded `provenance.placeholders` but `commissioning` did not refuse them; fixed in 0.3.1.
- **#125 — timer ports and feedback cycles:** a bare `Logical.Timer` reference (`a`) into a Real output can pass `commissioning` as `BooleanDelay.out` (a flag, not elapsed seconds); use explicit `.y` for elapsed time. Combinational feedback (for example `Logical.Not` driving its own input) is not refused at `commissioning`.
- **#124 — `tools/wb_queue`:** the Workbench batch queue does not yet fail closed when a source JSON is malformed or handles collide across survivors; repository tooling only (not in the wheel).

## [0.2.1] - 2026-12-10

Patch release after the 2026-12-10 Niagara 4.15 Workbench cross-check: activation, Add/hysteresis behavior, multi-bog paste with disjoint handles, copy isolation and restart confirmed on a throwaway station.

### Fixed

- CXF array→scalar connections no longer invent `yGai1..N` targets the exporter cannot write; the mismatch is refused with the connector path. Matching vector outputs of the same extent still expand, import and decode. (#82 / #84)
- Lockstep harness: empty OBC peer traces fail; `--skip-obc` stays unverified rather than a false pass. (#81 / #84)
- Python emitter PoC: public sequence outputs; unit-gain `Reals.Add` only (non-unit `k1`/`k2` refused); shared `make_block` validation. (#83 / #84)
- CXF graph comparator keeps integers beyond the float mantissa distinct (`2**53` vs `2**53+1`). (#84)
- Required CXF/OBC parity job hard-fails when the pinned OBC lockstep runner is missing; path filters cover emitter and array tests. (#84)
- Multi-archive Workbench paste: `import_cdl_json(..., handle_base=)` (and packs using `index * 0x1000`) avoid `h:` remapping collisions that wired Numeric onto Boolean `inB`. (#86). See [docs/station-parse-check.md](docs/station-parse-check.md).
- OBC pin bumped to `bca8427` (Validation.Add fresh translate + shared lockstep_add fixture). (#85)
- Hashed CXF Add fixture for offline `(1,2)→3` / `(1,4)→5` / `(-1,4)→3` checks. (#84)

## [0.2.0] - 2026-12-07

0.1.6 was a Python builder for kitControl wire sheets. 0.2.0 adds a CDL (ASHRAE Standard 231) front end on top of it: pybog reads a control sequence as CXF or CDL-JSON and writes the `.bog` from stock kitControl blocks.

### Added

- `bog_builder.cdl`, the CDL translator:
  - `import_cxf` and `cxf_to_cdl_document` read CXF (JSON-LD) as written by `modelica-json -o cxf --elementary`. Parameter values that refer to the block's own parameters, or do arithmetic on them, are evaluated; `parameters={...}` supplies a parameter that has no default.
  - `import_cxf` takes the path of a file modelica-json wrote and reads the other files of that directory (`cxf_dir=`, `pybog convert --cxf-dir`): sequences inside the sequence are expanded, `if` conditions are evaluated from the parameters, and constants and enumeration literals are read from their packages. Array instances are refused. (#67)
  - One reader, `cxf_importer.read_cxf`, serves `import_cxf` and the obc parity listing `cxf_graph.cxf_jsonld_to_graph`. The test job imports modelica-json output in both forms (`S231:` and `S231P:`) from `tests/fixtures/cxf_corpus/`; [docs/cxf-corpus.md](docs/cxf-corpus.md) has the result. (#66)
  - `import_cdl_json` reads a flat CDL-JSON document.
  - Of the 132 elementary block classes in the CDL package of the Modelica Buildings Library v14.0.0, 109 are mapped: 38 lower exactly to stock blocks, 65 lower with a documented difference, and 6 run in the offline simulator only and cannot be saved. The other 23 stop the import with the reason. 12 further names that are not classes of that package are still accepted. The table is in [docs/kitcontrol/index.md](docs/kitcontrol/index.md).
  - The registry has one row per v14 class (`CDL_V14_ELEMENTARY_CLASSES`), with the names that are not v14 classes apart in `CDL_ALIAS_MAPPINGS`. `coverage_summary()` reports offline-only and unmapped classes separately, and `unmapped_cdl_classes()` lists the unmapped ones.
  - `Routing.BooleanExtractSignal`, `IntegerExtractSignal`, `RealExtractSignal` and the three `VectorFilter` classes are folded into links. `Utilities.Assert` is accepted and not exported, as in the CXF importer. `Routing.BooleanExtractor` lowers to `kitControl:BooleanSelect`; the select numbering is not station-checked, so it stops a `commissioning` export.
  - `Reals.Ramp` has its `active` input: a `NumericDelay` behind a `NumericSwitch`. It does not restart from `u` when `active` rises, so it stops a `commissioning` export.
  - Export policies. `exploratory` (the default) writes every mappable block and records the findings on `builder.export_diagnostics`. `commissioning` raises `CommissioningExportError` for any sequence whose archive is known to differ from the CDL. See [https://bbartling.github.io/pybog/build-verification.html](https://bbartling.github.io/pybog/build-verification.html).
  - The CDL PID blocks are written to `kitControl:LoopPoint` with `proportionalConstant = k / r`, `integralConstant = 60 / Ti` (repeats per minute), Loop Action from `reverseActing` and the output limits from `yMin` and `yMax`. The gain units follow a station check; the lowering still stops a `commissioning` export. See [https://bbartling.github.io/pybog/build-verification.html](https://bbartling.github.io/pybog/build-verification.html#pid).
  - `bog_builder.cdl.flatten` turns `modelica-json -o json` output for a composite sequence into the flat document the importer reads.
  - Every imported sequence carries a wire-sheet text note that lists its blocks, inputs, outputs and export findings.
  - Offline simulators (`graph_from_builder`, `timed_graph_from_builder`) replay a built graph for comparison with reference traces.
    - Both raise `NotImplementedError` for a block type they do not model and for a link into a slot the block's model does not read, instead of leaving the output at its initial value.
    - The blocks with up to four inputs (`And`, `Or`, `Xor`, `Add`, `Multiply`, `Average`, `Maximum`, `Minimum`) read `inC` and `inD` when they are linked.
    - The timed simulator models `kitControl:BooleanSwitch`, `BooleanSelect`, `NumericDelay` and `LoopPoint` (PI only) from the kitControl guide.
    - `kitControl:Modulus` with a zero divisor gives NaN, as the kitControl guide says.
  - `normalize_cdl_graph` and `python -m bog_builder.cdl` write a sorted block, parameter and connection listing for diffing against other CDL tools.
- The `pybog` command (also `python -m bog_builder`): `pybog convert FILE` writes a `.bog` from a CXF or CDL-JSON file, with `--policy`, `--param NAME=VALUE`, `--cxf-dir`, `--format`, `-o` and `--no-note`.
- `bog_builder.bog_inspect`: `inspect_bog_archive`, `validate_bog_archive` and `assert_valid_bog` check a written archive for duplicate handles, unresolved link sources, unknown slots and link type mismatches.
- `BogFolderBuilder`:
  - `add_link` checks slot names and slot types when the link is added, and refuses a second driver for the same input slot. `strict_link_validation=True` also refuses a boolean-to-numeric or numeric-to-boolean link unless a converter is named.
  - `handle_base` keeps handles unique across several archives imported into one station folder.
  - Text notes on the wire sheet (`set_text_note`, `append_text_note`, `get_text_note`).
  - New blocks: `add_abs_value`, `add_modulus`, `add_power`, `add_square_root`, `add_exponential`, `add_log_natural`, `add_log_base10`, the trigonometric blocks (`add_sine`, `add_cosine`, `add_tangent`, `add_arc_sine`, `add_arc_cosine`, `add_arc_tangent`, `add_arc_tangent2`), `add_derivative`, `add_boolean_select`, `add_string_writable`, and the `add_cdl_*` helpers the importer uses.
  - `add_loop_point` writes `loopAction` (`"direct"` or `"reverse"`), `minimumOutput` and `maximumOutput`.
  - `save()` accepts a `pathlib.Path`.
- `bog_builder.__version__`.
- Python 3.13 and 3.14 are tested.

### Changed

- **Python 3.10 or newer is required** (0.1.6 declared 3.8). pydantic 2 or newer is required.
- `add_link` raises `ValueError` for an unknown slot or a second driver. 0.1.6 accepted both and wrote an archive whose links failed in the station.
- Wire-sheet layout places feedback loops as a group, so the blocks after a loop follow it.
- The repository's hand-written example sequences moved to `archive/`; new sequences are written as CDL.
- Package metadata: SPDX license expression, classifiers for the supported Python versions, and project URLs. `black` and `matplotlib` are no longer in the `dev` extra.
- `BogFolderBuilder` prints nothing. Its warnings go to the `bog_builder.builder` logger, and `debug=True` (now off by default) sends the layout trace there at `DEBUG` level. An unknown component type is warned about whether or not `debug` is set. (#71)
- `add_link` checks its four names with `LinkDefinition`, so the exported model and the builder apply the same rules. (#74)
- `add_loop_point` raises `ValueError` for a property it does not write; the other fixed-format blocks log a warning. Such a property used to be left out of the archive without a message. The LoopPoint property names are unchanged. (#74)
- The wheel and sdist include the Modelica Buildings Library license, unchanged, for the class descriptions in `bog_builder/cdl/cdl_class_docs.json`. (#73)

### Fixed

- `python -m bog_builder.analyzer` reads links from `b:Link` and `b:ConversionLink` properties. 0.1.6 looked for an element that `.bog` files do not contain, so every archive reported zero links and `compare` could not report a rewired input.
- `analyze` reports `missing_handles` for components only, and reports link sources that resolve to no component.
- The source distribution no longer ships part of the test suite without its fixtures.

### Removed

- `bog_builder.Analyzer`. It was always `None`; the analyzer is the module `bog_builder.analyzer`.
- `_parse_time_to_ms` is no longer listed in `bog_builder.__all__`. It can still be imported.
- `bog_builder.generate_llm_docs` is no longer in the wheel. It builds the repository's `context/` files and is now `tools/generate_llm_docs.py`; the repository's evidence, validation-note and output-folder helpers moved out of the package with it. (#70)
- The vendor's kitControl guide PDF is no longer in the repository; the docs point to the vendor's copy. (#73)

[0.3.1]: https://github.com/bbartling/pybog/blob/develop/CHANGELOG.md#031---2026-12-14
[0.3.0]: https://github.com/bbartling/pybog/blob/develop/CHANGELOG.md#030---2026-12-14
[0.2.1]: https://github.com/bbartling/pybog/blob/develop/CHANGELOG.md#021---2026-12-10
[0.2.0]: https://github.com/bbartling/pybog/blob/develop/CHANGELOG.md#020---2026-12-07
[0.1.6]: https://pypi.org/project/pybog/0.1.6/
