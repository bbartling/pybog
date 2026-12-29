![PyBog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# PyBog

**Turn an HVAC sequence of operation into a Niagara wiresheet.**

PyBog translates Modelica Control Description Language (CDL) into a `.bog` file built with stock Niagara `kitControl` blocks. No custom Niagara module is required.

[Downloads](https://github.com/bbartling/pybog/releases/tag/v0.4.0) · [PyPI](https://pypi.org/project/pybog/) · [Windows setup](docs/toolchain.md) · [Agent instructions](AGENTS.md) · [Discord](https://discord.gg/qjT3w9y3pu)

## Try PyBog 0.4.0

> Claude, use PyBog to model a two-chiller plant. Calculate cooling load from chilled-water flow and supply and return temperatures. Request the lag chiller above 85% of lead capacity for 10 minutes and release it below 60% for 15 minutes. Use a PID loop to control tower fan speed to a 78 °F condenser water supply setpoint. Ask me for missing design details, simulate a load ramp up and down, and flag any logic PyBog can’t export to Niagara.

[Control Description Language (CDL)](https://obc.lbl.gov/specification/cdl.html) is a vendor-independent way to describe building controls with connected blocks, standardized in ASHRAE 231.

1. **Write the sequence.** Claude or another coding agent connects CDL blocks in a Modelica file (`.mo`) and writes independent test cases. If one block can’t express a function, the agent can combine several. For example, a comparison and an on-delay timer can detect 10 minutes above 85% load.
2. **Run PyBog.** The agent pulls the prebuilt image from **GitHub Container Registry (GHCR)** and runs `pybog build` in Docker Desktop. PyBog uses OpenModelica to compile and simulate the sequence, compares the results with the test cases, and validates the CDL.
3. **Review the wiresheet.** PyBog maps supported CDL blocks to Niagara `kitControl` blocks and checks the `.bog` offline. If a required mapping is missing, PyBog stops without publishing the file. Open a successful build in licensed Niagara Workbench on Windows.

![A technician asks Claude for chiller logic. Claude and PyBog check the model, then the technician opens a sample hysteresis wiresheet in Niagara Workbench.](https://raw.githubusercontent.com/bbartling/pybog/develop/docs/media/pybog-flow.gif)

> [!NOTE]
> **PyBog is in alpha. Testers wanted!** On an isolated Niagara bench, watch **Platform → Application Director** for errors during `.bog` import and station startup. Check the wiresheet for missing or misrouted links and confirm the logic matches your sequence. [Testing and feedback guide](docs/bench-pilot.md)

## Can AI write CDL?

Three frontier coding agents competed on six HVAC tasks (trim/respond, staging, lead/lag pumps, and more). Scoring on the pinned OpenModelica toolchain shows a sharp funnel: syntax and simulation often pass while **commissioning Niagara export** fails when models use valid but **simulation-only** CDL blocks (no stock `kitControl` on any Niagara station). **Benchmark landing page** (tasks, prompts, figures, reproduction): [research/ai-modelica-bench/README.md](research/ai-modelica-bench/README.md). Full report: [research/ai-modelica-bench/results/REPORT.md](research/ai-modelica-bench/results/REPORT.md).

![Stage funnel (final attempts)](research/ai-modelica-bench/results/figures/funnel_final.png)

**Coverage** · [132 CDL classes reviewed](https://github.com/bbartling/pybog/blob/develop/docs/kitcontrol-coverage.md) · [Mapping differences](https://github.com/bbartling/pybog/blob/develop/docs/approximate-65.md) · [Export policy](docs/export-policy.md)

[Python and CXF](docs/CXF.md) · [MIT license](LICENSE) · [Third-party notices](LICENSE-modelica-buildings.html)
