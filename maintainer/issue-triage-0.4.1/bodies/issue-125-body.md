Observed at e86a6e6. Two ways a successful parity or replay result can misstate behavior.

**Timer endpoint identity**

Create a Logical.Timer with t=1, a Boolean input and a Real public output. Connect first from bare a, then from a.y. [normalized_graph.py L13–21](https://github.com/bbartling/pybog/blob/e86a6e6/src/bog_builder/cdl/normalized_graph.py#L13-L21) makes both graphs identical. Commissioning refused explicit a.y as offline-only but accepted bare a and linked BooleanDelay.out through a Boolean-to-numeric converter. That replaces elapsed seconds with a flag. See importer.py L319–333, L356–377 and L1264–1271. [CDL Timer](https://github.com/lbl-srg/modelica-buildings/blob/v14.0.0/Buildings/Controls/OBC/CDL/Logical/Timer.mo) has distinct outputs.

- [ ] Canonicalize before selecting implementations. Resolve bare Timer to elapsed y or require explicit ports, consistently across graph comparison, CLI, CXF and simulation. Test y, passed, both together, and bare. Verify elapsed time actually exceeds 1 s and continues increasing. Test both startup states and threshold boundaries.

**Unsettled feedback**

A Logical.Not block feeding its own u and public z is inconsistent. It passes commissioning. graph_from_builder(...).step returned true. The timed evaluator returned false. Adding an unrelated Not fed by an external input changed the first result to false. This is a deliberately invalid negative control. [simulator.py L215–243](https://github.com/bbartling/pybog/blob/e86a6e6/src/bog_builder/cdl/simulator.py#L215-L243) takes a fixed number of passes and [timed_simulator.py L1500–1530](https://github.com/bbartling/pybog/blob/e86a6e6/src/bog_builder/cdl/timed_simulator.py#L1500-L1530) silently returns on exhaustion.

- [ ] Fail with a diagnostic naming the loop when iteration is exhausted. Do not commit unsettled state. Distinguish permitted stateful feedback from pure combinational loops before commissioning. Include reorder and unrelated-block invariance tests.
- [ ] Verify Logical.Pre explicitly against event semantics. A 0 ms BooleanDelay is not evidence of event memory. Test a feedback case, pre_u_start and same-time events before qualification. Keep valid Hysteresis and Latch behavior covered.


### Triage 2026-12-29
- [ ] Timer.y normalization — in flight [#154](https://github.com/bbartling/pybog/pull/154); check when merged
