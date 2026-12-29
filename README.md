![PyBog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# PyBog

**Turn an HVAC sequence of operation into a Niagara wiresheet.**

PyBog translates Modelica Control Description Language (CDL) into a `.bog` file built with stock Niagara `kitControl` blocks. No custom Niagara module is required.

[PyPI](https://pypi.org/project/pybog/) · [Windows setup](docs/toolchain.md) · [Agent instructions](AGENTS.md) · [Discord](https://discord.gg/qjT3w9y3pu)

## Test the 0.4.0 preview

[Download the Niagara test pack](https://raw.githubusercontent.com/bbartling/pybog/develop/pilot/PyBog-ExhaustFan-Bench.zip) for a licensed Windows bench, or [try the Windows compiler](https://raw.githubusercontent.com/bbartling/pybog/develop/pilot/PyBog-Windows-Preview.zip) with Docker Desktop. Extract the ZIP and open **OPEN-FIRST.txt**. [Send feedback](pilot/README.md) without a GitHub account.

## Try an exhaust fan

Give a coding agent with access to this project the following request.

> Use PyBog to run an exhaust fan only when occupied. Start above 78 °F, stop below 76 °F, and hold the previous state in between. Test the sequence and return the Niagara file.

The agent writes the Modelica source and runs the checks in Docker. **GitHub Container Registry (GHCR)** hosts the prebuilt image with PyBog, OpenModelica, and the CDL libraries. Workbench stays on Windows.

![Hysteresis logic and the resulting Workbench wiresheet](https://raw.githubusercontent.com/bbartling/pybog/develop/docs/media/pybog-flow.gif)

**Bench testing** · Verify each file in an isolated Niagara station before field use. [Technician guide](docs/bench-pilot.md)

**Coverage** · [132 CDL classes reviewed](https://github.com/bbartling/pybog/blob/develop/docs/kitcontrol-coverage.md) · [Mapping differences](https://github.com/bbartling/pybog/blob/develop/docs/approximate-65.md) · [Export policy](docs/export-policy.md)

[Python and CXF](docs/CXF.md) · [MIT license](LICENSE) · [Third-party notices](LICENSE-modelica-buildings.html)
