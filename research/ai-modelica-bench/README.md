# AI CDL benchmark

**Round 2** (G36 library ground truth): [round2/REPORT.md](round2/REPORT.md)

Three coding agents (Grok 4.7, Claude Opus 5.6, Gemini 4 Neon) each had to write **six HVAC control sequences** in Modelica CDL; every **final** `.mo` file was checked against a reference implementation (compile, simulate, match behavior, export to Niagara).

**[Full report — task table, scores, charts](results/REPORT.md)**

| What | Where |
|------|--------|
| Task specs agents read | [tasks/CONTESTANT_BRIEF.md](tasks/CONTESTANT_BRIEF.md), [tasks/T1_cooling_enable.md](tasks/T1_cooling_enable.md) … [T6_lead_lag_pumps.md](tasks/T6_lead_lag_pumps.md) |
| Reference Modelica | [reference/AIBench/](reference/AIBench/) |
| Agent submissions | [submissions/](submissions/) |
| Scores | [results/scores.json](results/scores.json) |

**Reproduce** (pinned [toolchain](https://github.com/bbartling/pybog/blob/develop/docs/toolchain.md)):

```bash
export PYBOG_IN_TOOLCHAIN=1
cd research/ai-modelica-bench
python3 bench/score.py --submissions submissions --reference reference
python3 bench/report.py
```