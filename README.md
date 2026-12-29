![PyBog](https://raw.githubusercontent.com/bbartling/pybog/develop/pybog_image.png)

# PyBog

**Turn an HVAC sequence of operation into a Niagara wiresheet.**

PyBog translates Modelica Control Description Language (CDL) into a `.bog` file built with stock Niagara `kitControl` blocks. No custom Niagara module is required.

[Downloads](https://github.com/bbartling/pybog/releases/tag/v0.4.0) · [PyPI](https://pypi.org/project/pybog/) · [Windows setup](docs/toolchain.md) · [Agent instructions](AGENTS.md) · [Discord](https://discord.gg/qjT3w9y3pu)

## Try PyBog 0.4.0

> Claude, use PyBog to model a two-chiller plant. Calculate cooling load from chilled-water flow and supply and return temperatures. Request the lag chiller above 85% of lead capacity for 10 minutes and release it below 60% for 15 minutes. Use a PID loop to control tower fan speed to a 78 °F condenser water supply setpoint. Ask me for missing design details, simulate a load ramp up and down, and flag any logic PyBog can’t export to Niagara.

Claude builds the sequence from Control Description Language (CDL) blocks in a Modelica file (`.mo`) and writes independent test cases on your Windows laptop. It pulls the prebuilt PyBog image from **GitHub Container Registry (GHCR)** and runs OpenModelica, CDL validation and simulation in Docker Desktop. PyBog maps supported CDL logic to Niagara blocks and checks the `.bog` offline. If a required mapping is missing, the build stops without publishing a file. Open a successful build in licensed Niagara Workbench.

![A technician asks Claude for chiller logic. Claude and PyBog check the model, then the technician opens a sample hysteresis wiresheet in Niagara Workbench.](https://raw.githubusercontent.com/bbartling/pybog/develop/docs/media/pybog-flow.gif)

**Bench testing** · Verify each file in an isolated Niagara station before field use. [Technician guide](docs/bench-pilot.md)

**Coverage** · [132 CDL classes reviewed](https://github.com/bbartling/pybog/blob/develop/docs/kitcontrol-coverage.md) · [Mapping differences](https://github.com/bbartling/pybog/blob/develop/docs/approximate-65.md) · [Export policy](docs/export-policy.md)

[Python and CXF](docs/CXF.md) · [MIT license](LICENSE) · [Third-party notices](LICENSE-modelica-buildings.html)
