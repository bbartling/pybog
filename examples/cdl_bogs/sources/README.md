# CDL-JSON sequence sources

These minimal CDL-JSON documents follow the structure produced by [LBNL modelica-json](https://github.com/lbl-srg/modelica-json) (Control Description Language / ASHRAE Standard 231). They are authored in-repo for PyBog regression and example generation; formatting aligns with the public modelica-json `test/reference/json` corpus.

**License:** modelica-json is part of the OpenBuildingControl tooling ecosystem maintained by Lawrence Berkeley National Laboratory. When exporting from the upstream parser, retain its license and attribution files alongside vendored JSON.

**Gap markers:** Sequences that require `CDL.Reals.G36.TrimAndRespond` or `CDL.Reals.Hysteresis` note the gap in the parent [README](../README.md); those blocks are not imported automatically.