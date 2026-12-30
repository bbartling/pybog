# Can AI agents write HVAC control sequences in Modelica?

## Abstract

This benchmark tests whether a coding AI agent can turn a written HVAC control sequence into a Modelica Control Description Language (CDL) block that compiles and behaves like the official ASHRAE Guideline 36 (G36) implementation in Modelica Buildings Library 14.0.0, or like a hand-written reference. PyBog translates CDL into Niagara kitControl `.bog` wire sheets, so incorrect control logic matters even when the block compiles. Other models can be tested with the [contestant instructions](AGENTS.md).

## Method

### Tasks

Agents receive these [task descriptions](round2/tasks/).

- **T1, duct static pressure reset.** Lower duct pressure when zones are satisfied; raise it when several zones need more pressure.
- **T2, supply air temperature reset.** Set supply air temperatures for a single-zone air handler from its heating and cooling demands.
- **T3, suppression after a setpoint change.** Signal when the wait after a setpoint change ends.
- **T4, economizer damper limits.** Set outdoor and return air damper limits from outdoor air temperature, supply fan status, and freeze protection.
- **T5, chiller stage-up.** Command an additional chiller after sustained plant load.
- **T6, economizer cutoff.** Return the ASHRAE 90.1 dry-bulb economizer cutoff temperature for climate zone 4A.
- **T7, lead/lag pumps.** Alternate two pumps based on runtime and switch pumps if the lead pump faults.

### Rules

Agents may use only elementary CDL blocks. They may not read the benchmark's `reference/` folder or the Buildings G36 package. Each first version is committed as `attempt_0` before any compiler run. The agent then uses OpenModelica 1.26.3 and Buildings 14.0.0 in a GitHub Container Registry (GHCR) image pinned by digest. One repair per task is allowed, using only compiler and CDL feedback; the result is saved as `final`. Without a repair, `final` copies `attempt_0`.

### Scoring

The final block must pass an OpenModelica model check, CDL validation, and simulation. Reference and agent blocks receive the same fixed, stepwise inputs. Output is recorded every 10 simulated seconds and at events. Simulations last 3 hours (T1), 2 hours (T2, T4), 90 minutes (T3), 4 hours (T5), 60 seconds (T6), or 20 minutes (T7), where the weekly pump rotation is shortened to 120 seconds.

The scorer pairs rows by position over the first $M$ rows, the length of the shorter output file. For output $j$, $y_{j,k}$ is the reference value, $\hat{y}_{j,k}$ the agent's value, and $S_j$ a fixed normalization span. Analog outputs use normalized root-mean-square and maximum errors:

$$
\mathrm{NRMSE}_j = \frac{1}{S_j}\sqrt{\frac{1}{M}\sum_{k=1}^{M}\left(y_{j,k}-\hat{y}_{j,k}\right)^2},
\qquad
E_j = \max_{1 \le k \le M}\left|y_{j,k}-\hat{y}_{j,k}\right|.
$$

Discrete outputs use agreement $A_j$ between rounded values and the distance $D_j$ from each reference switching time in $\mathcal{E}_j$ to the nearest agent switching time in $\hat{\mathcal{E}}_j$:

$$
A_j = \frac{1}{M}\sum_{k=1}^{M}\mathbf{1}\left[\operatorname{round}(y_{j,k}) = \operatorname{round}(\hat{y}_{j,k})\right],
\qquad
D_j = \max_{t \in \mathcal{E}_j} \min_{\hat{t} \in \hat{\mathcal{E}}_j}\left|t-\hat{t}\right|.
$$

If the reference never switches, $D_j=0$; if the reference switches and the agent's output does not, $D_j=\infty$.

| Task | Acceptance limits for each output |
|---|---|
| T1 | NRMSE ≤ 2% (span 333 Pa), maximum error ≤ 5 Pa |
| T2 | NRMSE ≤ 2% (span 14 K), maximum error ≤ 0.35 K |
| T3 | Agreement ≥ 98%, switching time error ≤ 180 s |
| T4 | NRMSE ≤ 3% (span 1), maximum error ≤ 0.08 (damper fraction) |
| T5 | Agreement ≥ 97%, switching time error ≤ 120 s |
| T6 | NRMSE ≤ 0.1% (span 20 K), maximum error ≤ 0.05 K |
| T7 | Agreement ≥ 99%, switching time error ≤ 5 s |

Let $q_i = 1$ if task $i$ passes the model check, CDL validation, and simulation, and $q_i = 0$ otherwise. Each scored output $j \in J_i$ contributes $c_{ij}$, using the limits in the table:

$$
c_{ij}=
\begin{cases}
\mathbf{1}\left[\mathrm{NRMSE}_{ij}\le\epsilon_{ij}\right]
\mathbf{1}\left[E_{ij}\le\delta_{ij}\right] \quad \text{(analog)} \\
\mathbf{1}\left[A_{ij}\ge\alpha_{ij}\right]
\mathbf{1}\left[D_{ij}\le\tau_{ij}\right] \quad \text{(discrete)}
\end{cases}
$$

The task result and the equally weighted pass rate over $N = 7$ tasks are:

$$
p_i = q_i \prod_{j \in J_i} c_{ij},
\qquad
R = \frac{1}{N}\sum_{i=1}^{N} p_i.
$$

Export to `.bog` is recorded separately and does not affect the pass rate. See [round2/bench](round2/bench/) for the implementation.

## Results

Behavioral results are shown for the final blocks in the [submissions](round2/submissions/). Claude 5.6 and OpenAI Astra 6.3 have not been run.

| Task | grok-4.5 | grok-4.6 | grok-4.7 | Claude 5.6 (pending) | OpenAI Astra 6.3 (pending) |
|---|:---:|:---:|:---:|:---:|:---:|
| T1 Duct static pressure reset | Pass | Pass | Fail | — | — |
| T2 Supply air temperature reset | Pass | Fail | Fail | — | — |
| T3 Suppression after a setpoint change | Pass | Pass | Fail | — | — |
| T4 Economizer damper limits | Fail | Fail | Fail | — | — |
| T5 Chiller stage-up | Pass | Pass | Pass | — | — |
| T6 Economizer cutoff | Pass | Pass | Pass | — | — |
| T7 Lead/lag pumps | Fail | Fail | Fail | — | — |
| Pass rate | 71% (5/7) | 57% (4/7) | 29% (2/7) | — | — |

![Percentage of seven tasks matching the reference, by model](figures/pass_rate.png)

The agents' logs report that 20 of 21 first versions compiled (7/7 for Grok 4.5, 7/7 for Grok 4.6, 6/7 for Grok 4.7). All 21 final blocks passed the model check, CDL validation, and simulation, but only 11 passed the behavior test. Each passing trajectory matched exactly.

## Discussion

Grok 4.5 failed only T4 and T7. Grok 4.6 additionally failed T2, where its heating and economizer setpoint differed by up to 7.5 K while its cooling setpoint was correct. Grok 4.7 made the same T2 error, began trimming duct pressure 120 seconds early in T1, and ignored the second setpoint change in T3. Its single repair, connecting an open latch input in T3, fixed translation but not this behavior.

T4 and T7 should be reviewed before ranking models. In the recorded T4 reference, the outdoor air damper limit was 15% with outdoor air below the 18 °C cutoff and 100% at 20 °C. All three agents produced the conventional opposite response. In T7, all three agents agreed with the reference at every midpoint between the 10-second samples. Their recorded failures are mostly caused by comparing rows by position: different numbers of event rows put the files out of alignment. The agents also omitted a pump switch that the reference made at the final instant.

Limitations: seven tasks with one input sequence each, one run per model, and simulation only, with no test on a Niagara station.

## Run settings

The Grok models ran as Cursor cloud agents on December 29, 2026, with each model's default reasoning setting (no effort override), one run per model. Those runs used image digest `sha256:0eb0fb3b…`, recorded in full in the [reference manifest](round2/results/reference_manifest.json). Comparison runs should use the same default reasoning setting or state the setting used, and record `reasoning_effort` and `harness` in each `log.json`.

## Reproduce scoring

From the repository root, with Docker and `pip install -e .` ready:

```bash
export PYBOG_TOOLCHAIN_IMAGE="$(python3 -c 'import json; m=json.load(open("pybog-toolchain.json")); print(m["image"]+"@"+m["image_digest"])')"
docker pull "$PYBOG_TOOLCHAIN_IMAGE"
cd research/ai-modelica-bench/round2
python3 bench/score_r2.py --submissions submissions --reference reference
python3 -m pip install -r requirements-bench.txt
python3 ../figures/make_figures.py
```

Scoring rewrites `results/scores.json`, `results/scores.csv`, and the saved agent trajectories, so run it without `--model` to keep every model in the report.
