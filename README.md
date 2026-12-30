![PyBog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# PyBog

**Turn an HVAC sequence of operation into a Niagara wiresheet.**

PyBog translates Modelica Control Description Language (CDL) into a `.bog` file built with stock Niagara `kitControl` blocks. No custom Niagara module is required.

Documentation: [bbartling.github.io/pybog](https://bbartling.github.io/pybog/) · [PyPI](https://pypi.org/project/pybog/) · [Agent instructions](AGENTS.md) · [Discord](https://discord.gg/qjT3w9y3pu)

## For coding agents

1. **Install** the package: `pip install pybog`
2. **Pull** the pinned compiler image (digest in [`pybog-toolchain.json`](pybog-toolchain.json); see [toolchain.md](docs/toolchain.md)) and run builds in Docker Desktop on Windows or directly on Linux.
3. **Point** your agent at this repository (`AGENTS.md`, `docs/ai-agent-workflow.md`, `context/kitControlIntrol.txt`).
4. **Describe** the control sequence in plain language; the agent authors Modelica CDL (`.mo`), requirement cases, and runs `pybog build`.
5. **Validate** offline (BogCheck decode on a licensed host when available). For optional live station parse checks, follow [station-parse-check.md](docs/station-parse-check.md) on a human-named throwaway station only.

[Control Description Language (CDL)](https://obc.lbl.gov/specification/cdl.html) is a vendor-independent way to describe building controls with connected blocks, standardized in ASHRAE 231.

![A technician asks Claude for chiller logic. Claude and PyBog check the model, then the technician opens a sample hysteresis wiresheet in Niagara Workbench.](https://raw.githubusercontent.com/bbartling/pybog/develop/docs/media/pybog-flow.gif)

> [!WARNING]
> PyBog is in beta, so use it at your own discretion. Your AI agent checks that the .bog file opens cleanly in the Workbench tool, but that is not a field test. Before anything goes near a live HVAC system, open the .bog on a station on your laptop and check three things: Platform → Application Director shows no errors, every wire on the wiresheet is connected, and the control logic behaves correctly when you test it. Only deploy to a live station such as a JACE after rigorous offline testing on your laptop station.

Research: [AI Modelica benchmark report](research/ai-modelica-bench/README.md). kitControl mappings and export policy are on the [documentation site](https://bbartling.github.io/pybog/).

[MIT license](LICENSE) · [Third-party notices](LICENSE-modelica-buildings.html)
