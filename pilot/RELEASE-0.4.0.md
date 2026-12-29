## From an HVAC sequence to a Niagara wiresheet

PyBog 0.4.0 adds a Modelica CDL workflow for building and checking Niagara wiresheets. A local coding assistant can write the controller and independent test cases, run OpenModelica in Docker Desktop and return a `.bog` built with stock `kitControl` blocks.

### Choose a download

- **[Windows compiler](https://github.com/bbartling/pybog/releases/download/v0.4.0/PyBog-Windows.zip)** for authoring and simulation. The bundle pins the Linux compiler image hosted on GitHub Container Registry (GHCR). Licensed Workbench stays on Windows.
- **[Exhaust fan bench pack](https://github.com/bbartling/pybog/releases/download/v0.4.0/PyBog-ExhaustFan-Bench.zip)** for testing a generated file in licensed Niagara. Includes headless BogCheck sources and a feedback form. No Docker, Python, GitHub account or AI assistant required.

Extract one ZIP and read **OPEN-FIRST.txt**. Python users can install the optional library and command line interface with `pip install pybog==0.4.0`. Existing CXF conversion remains available.

### Help verify the Windows workflow

This is a software release for isolated bench testing. Windows Docker Desktop, licensed Niagara decode and station behavior need volunteer verification. Use a disposable local station disconnected from equipment. Never import the example into a production station or a JACE.

Keep Application Director visible during import and startup. Record the decode, wiresheet appearance, link activation and functional behavior separately. Return a reviewed, redacted Markdown file via [Discord](https://discord.gg/qjT3w9y3pu), email to your pilot contact or [GitHub Issues](https://github.com/bbartling/pybog/issues/new). Leave customer data, raw logs and credentials off the report.
