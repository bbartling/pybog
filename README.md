![PyBog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# PyBog

**Turn an HVAC sequence of operation into a Niagara wiresheet.**

PyBog translates Modelica Control Description Language (CDL) into a `.bog` file built with stock Niagara `kitControl` blocks. No custom Niagara module is required.

[PyPI](https://pypi.org/project/pybog/) · [Toolchain (GHCR)](docs/toolchain.md) · [Agent instructions](AGENTS.md) · [Discord](https://discord.gg/qjT3w9y3pu)

## For coding agents

1. **Install** the package: `pip install pybog`
2. **Pull** the pinned compiler image (digest in [`pybog-toolchain.json`](pybog-toolchain.json); see [toolchain.md](docs/toolchain.md)) and run builds in Docker Desktop on Windows or directly on Linux.
3. **Point** your agent at this repository (`AGENTS.md`, `docs/ai-agent-workflow.md`, `context/kitControlIntrol.txt`).
4. **Describe** the control sequence in plain language; the agent authors Modelica CDL (`.mo`), requirement cases, and runs `pybog build`.
5. **Validate** offline (BogCheck decode on a licensed host when available). For optional live station parse checks, follow [station-parse-check.md](docs/station-parse-check.md) on a human-named throwaway station only.

[Control Description Language (CDL)](https://obc.lbl.gov/specification/cdl.html) is a vendor-independent way to describe building controls with connected blocks, standardized in ASHRAE 231.

![A technician asks Claude for chiller logic. Claude and PyBog check the model, then the technician opens a sample hysteresis wiresheet in Niagara Workbench.](https://raw.githubusercontent.com/bbartling/pybog/develop/docs/media/pybog-flow.gif)

> [!NOTE]
> **PyBog is in beta.** A successful `pybog build` and BogCheck PASS mean the archive **decodes**; station runtime still needs your own verification when you care about deployment.

Research: [AI CDL benchmark](research/ai-modelica-bench/README.md) · [kitControl coverage](docs/kitcontrol-coverage.md) · [Mapping differences](docs/approximate-65.md) · [Export policy](docs/export-policy.md)

[CXF input](docs/CXF.md) · [MIT license](LICENSE) · [Third-party notices](LICENSE-modelica-buildings.html)
