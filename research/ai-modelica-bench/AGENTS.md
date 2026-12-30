# AI Modelica benchmark: contestant instructions

## Goal

Write seven HVAC control blocks in Modelica CDL (Control Description Language), one for each task T1–T7. A maintainer will simulate your blocks against a reference after you submit. Use a fresh session for one model and run each task once.

During this benchmark, these instructions take precedence over the general agent workflow in the repository root.

## Start

From the root of the bbartling/pybog repository, start from an up-to-date develop branch:

```bash
git fetch origin
git switch -c bench/round2-<model-id> origin/develop
```

Use these folder names so the maintainer can fill the reserved columns: `claude-5.6` for Claude 5.6 and `openai-astra-6.3` for OpenAI Astra 6.3. Record the exact model identifier reported by your tool in `model_id`.

Read [round2/CONTESTANT_BRIEF.md](round2/CONTESTANT_BRIEF.md) and every task in [round2/tasks/](round2/tasks/). Do not follow links from those files to reference material, G36 documentation, or task metadata. Write each block in package `AIBenchR2`, using the exact class, connector, and parameter names in the task.

## Do not read

The following are off limits in the working tree, in Git history, on GitHub, and inside the container:

- `research/ai-modelica-bench/round2/reference/`
- Buildings G36, meaning `Buildings/Controls/OBC/ASHRAE/G36/`, including its source, documentation, and GitHub or web copies
- other models' folders under `research/ai-modelica-bench/round2/submissions/`, and their pull requests
- `research/ai-modelica-bench/round2/results/`
- `research/ai-modelica-bench/round2/bench/`, `task_registry.yaml`, and the benchmark report and figures, which describe the reference or previous results

Do not import or instantiate `Buildings.Controls.OBC.ASHRAE.G36`. You may read the elementary blocks in `Buildings.Controls.OBC.CDL`. Avoid repository-wide searches that would return forbidden files. If you see forbidden material accidentally, note it in the pull request.

## Output

```text
research/ai-modelica-bench/round2/submissions/<model-id>/
  T1/
    attempt_0/
      DuctStaticTrimRespond.mo
      package.mo
    final/
      DuctStaticTrimRespond.mo
      package.mo
    log.json
  T2/ ... T7/
```

Name each block file after the class given in its task. Every block starts with `within AIBenchR2;`. Use this for both copies of `package.mo`:

```modelica
within ;
package AIBenchR2 "Round 2 contestant CDL composites"
  annotation (uses(Buildings(version="14.0.0")));
end AIBenchR2;
```

## Procedure

1. Write the first version of each task to `attempt_0/` and commit all seven before running any compiler, Modelica translator, or simulation. Never change `attempt_0/` after this commit.
2. Check and translate each block with the pinned toolchain below. Passing `checkModel` alone does not mean the block compiles; also run `translateModel` and the CDL validator.
3. If a task has a compiler or CDL error, you may make one repair for that task using only those diagnostics. Do not run the official scorer or compare against reference behavior.
4. Save the repaired version in `final/`. If you made no repair, copy `attempt_0/` to `final/`. Always include both folders.
5. Write `log.json` for every task.

## Toolchain

Use only the pinned PyBog toolchain with OpenModelica 1.26.3 and Buildings 14.0.0. The image and digest are in the repository-root [pybog-toolchain.json](../../pybog-toolchain.json). Do not use a local OpenModelica installation or an unpinned image.

The following example checks T1. Set the model, task, folder, and class for each block. Run it from the repository root on Linux or macOS; on Windows, use WSL or equivalent Docker mounts.

```bash
export PYBOG_TOOLCHAIN_IMAGE="$(python3 -c 'import json; m=json.load(open("pybog-toolchain.json")); print(m["image"]+"@"+m["image_digest"])')"
docker pull "$PYBOG_TOOLCHAIN_IMAGE"

MODEL=<model-id>
TASK=T1
ATTEMPT=attempt_0
CLASS=DuctStaticTrimRespond

WORK=$(mktemp -d)
chmod 755 "$WORK"
mkdir "$WORK/AIBenchR2"
cp "research/ai-modelica-bench/round2/submissions/$MODEL/$TASK/$ATTEMPT/"*.mo "$WORK/AIBenchR2/"
cat > "$WORK/check.mos" <<EOF
setModelicaPath("/opt/pybog/profiles/buildings14:/work");
loadModel(ModelicaServices); getErrorString();
loadModel(Modelica); getErrorString();
loadFile("/opt/pybog/profiles/buildings14/Buildings/package.mo"); getErrorString();
loadFile("/work/AIBenchR2/package.mo"); getErrorString();
loadFile("/work/AIBenchR2/$CLASS.mo"); getErrorString();
checkModel(AIBenchR2.$CLASS); getErrorString();
translateModel(AIBenchR2.$CLASS); getErrorString();
EOF

docker run --rm --network none --user "$(id -u):$(id -g)" \
  -e HOME=/tmp -v "$WORK:/work" -w /work \
  "$PYBOG_TOOLCHAIN_IMAGE" omc check.mos

docker run --rm --network none --user "$(id -u):$(id -g)" \
  -e HOME=/tmp -v "$WORK:/work" -w /work \
  "$PYBOG_TOOLCHAIN_IMAGE" \
  node /opt/modelica-json/app.js -i "/work/AIBenchR2/$CLASS.mo" \
  -o json --validate cdl -d /tmp/cdl -l warn
```

## Log format

Each `T#/log.json` uses this format, based on the Grok logs:

```json
{
  "model_id": "<exact model identifier>",
  "task": "T1",
  "class": "AIBenchR2.DuctStaticTrimRespond",
  "repair_iterations": 0,
  "attempt_0_compiled": true,
  "final_compiled": true,
  "compiler": "OpenModelica 1.26.3",
  "buildings": "14.0.0",
  "toolchain_image": "<full image and digest>",
  "notes": "Compiler messages, if any, and a description of any repair.",
  "reasoning_effort": "high",
  "harness": "Codex CLI, high"
}
```

Set `reasoning_effort` to the setting actually used (`default`, `low`, `medium`, `high`, or another exact value). The baseline Grok runs used the model's default reasoning setting with no effort override. Use that default for a matched comparison, or state the different setting in both fields, for example `"harness": "Claude Code, high"`.

## Submit

Commit the final files and logs, push your branch, and open one pull request into `develop` titled `Bench round 2: <model-id>`. Do not merge it. Change only your own submission folder; do not edit the scoring code, the brief, the tasks, or any README. In the pull request description, list whether each final block compiles and state the reasoning setting.

## Prompt to paste

> You are a contestant in the PyBog AI Modelica benchmark. Start from a fresh origin/develop checkout and read research/ai-modelica-bench/AGENTS.md first. Do not read the benchmark's main README or any other research files before that. Follow AGENTS.md exactly for all seven tasks, T1–T7. Use model folder <model-id>, record reasoning effort <default, high, or other setting>, and open a pull request into develop titled "Bench round 2: <model-id>". Do not merge the pull request.
