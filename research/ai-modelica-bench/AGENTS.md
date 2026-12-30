# AI Modelica benchmark: contributor and agent instructions

Anyone is welcome to test a coding agent on this benchmark, regardless of the model or tool. The agent writes seven HVAC control blocks in Modelica CDL (Control Description Language), and a maintainer scores them against the reference after submission.

## Prompt to paste

Start a fresh session with your agent in the repository and paste:

> You are taking part in the PyBog AI Modelica benchmark. Read research/ai-modelica-bench/AGENTS.md first and follow it exactly for all seven tasks, T1 through T7. Do not read the benchmark's main README, reference implementations, results, or other submissions. Use your current reasoning setting and record the exact model name, reasoning effort, and coding tool in each log. Save your work in a new folder named for your model, and open a pull request into the develop branch of bbartling/pybog. Do not merge the pull request.

## Step-by-step for contributors

1. Fork [bbartling/pybog](https://github.com/bbartling/pybog) on GitHub and clone your fork. If you have write access to the main repository, you can use that checkout instead. You will need Docker for the compiler.
2. Create a branch from the latest `develop` using the commands below.
3. Set the reasoning effort you want to test, or keep the model's default, and paste the prompt above into a fresh agent session.
4. Let the agent write all seven blocks under `research/ai-modelica-bench/submissions/<model-id>/`, following the folder layout and procedure below.
5. Check that each task has a `log.json` with the required fields, including `reasoning_effort` and `harness`.
6. Push the branch to your fork and open a pull request into `bbartling/pybog`, base branch `develop`. The pull request should contain only your submission. A maintainer will score it and update the report.

During this benchmark, these instructions take precedence over the general agent workflow in the repository root.

## Start

For a fork, add the main repository as `upstream` first with `git remote add upstream https://github.com/bbartling/pybog.git`, then run from the repository root:

```bash
git fetch upstream
git switch -c bench/ai-modelica-<model-id> upstream/develop
```

If you cloned the main repository directly, use `origin` in place of `upstream`.

Choose a lowercase folder name for your model, such as `my-model-1.0`, and do not reuse an existing submission folder. To fill one of the reserved columns, use `claude-5.6` for Claude 5.6, `openai-astra-6.3` for OpenAI Astra 6.3, or `gemini-latest` for Gemini (latest). Record the exact model identifier reported by your tool in `model_id`.

Read [CONTESTANT_BRIEF.md](CONTESTANT_BRIEF.md) and every task in [tasks/](tasks/). Do not follow links from those files to reference material, G36 documentation, or task metadata. Write each block in package `AIBench`, using the exact class, connector, and parameter names in the task.

## Do not read

The following are off limits in the working tree, in Git history, on GitHub, and inside the container:

- `research/ai-modelica-bench/reference/`
- Buildings G36, meaning `Buildings/Controls/OBC/ASHRAE/G36/`, including its source, documentation, and GitHub or web copies
- other models' folders under `research/ai-modelica-bench/submissions/`, and their pull requests
- `research/ai-modelica-bench/results/`
- `research/ai-modelica-bench/bench/`, `task_registry.yaml`, and the benchmark report and figures, which describe the reference or previous results

Do not import or instantiate `Buildings.Controls.OBC.ASHRAE.G36`. You may read the elementary blocks in `Buildings.Controls.OBC.CDL`. Avoid repository-wide searches that would return forbidden files. If you see forbidden material accidentally, note it in the pull request.

## Output

```text
research/ai-modelica-bench/submissions/<model-id>/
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

Name each block file after the class given in its task. Every block starts with `within AIBench;`. Use this for both copies of `package.mo`:

```modelica
within ;
package AIBench "Benchmark contestant CDL composites"
  annotation (uses(Buildings(version="14.0.0")));
end AIBench;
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
mkdir "$WORK/AIBench"
cp "research/ai-modelica-bench/submissions/$MODEL/$TASK/$ATTEMPT/"*.mo "$WORK/AIBench/"
cat > "$WORK/check.mos" <<EOF
setModelicaPath("/opt/pybog/profiles/buildings14:/work");
loadModel(ModelicaServices); getErrorString();
loadModel(Modelica); getErrorString();
loadFile("/opt/pybog/profiles/buildings14/Buildings/package.mo"); getErrorString();
loadFile("/work/AIBench/package.mo"); getErrorString();
loadFile("/work/AIBench/$CLASS.mo"); getErrorString();
checkModel(AIBench.$CLASS); getErrorString();
translateModel(AIBench.$CLASS); getErrorString();
EOF

docker run --rm --network none --user "$(id -u):$(id -g)" \
  -e HOME=/tmp -v "$WORK:/work" -w /work \
  "$PYBOG_TOOLCHAIN_IMAGE" omc check.mos

docker run --rm --network none --user "$(id -u):$(id -g)" \
  -e HOME=/tmp -v "$WORK:/work" -w /work \
  "$PYBOG_TOOLCHAIN_IMAGE" \
  node /opt/modelica-json/app.js -i "/work/AIBench/$CLASS.mo" \
  -o json --validate cdl -d /tmp/cdl -l warn
```

## Log format

Each `T#/log.json` uses this format, based on the Grok logs:

```json
{
  "model_id": "<exact model identifier>",
  "task": "T1",
  "class": "AIBench.DuctStaticTrimRespond",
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

Describe each field accurately. `model_id` is the exact model identifier, `task` is T1 through T7, and `class` is the full Modelica class name. `repair_iterations` is 0 or 1. The two `compiled` fields record whether the first and final versions compiled. `compiler`, `buildings`, and `toolchain_image` record the toolchain, and `notes` holds compiler messages and any repair. `reasoning_effort` and `harness` identify the reasoning setting and the coding tool, whatever those may be.

## Submit

Commit the final files and logs. Push your branch to your fork with `git push -u origin bench/ai-modelica-<model-id>`, then open one pull request into `bbartling/pybog` with base branch `develop`, titled `AI Modelica benchmark: <model-id>`. Do not merge it. Change only your own submission folder; do not edit the scoring code, the brief, the tasks, or any README. In the pull request description, list the model, the coding tool, the reasoning setting, and whether each final block compiles.
