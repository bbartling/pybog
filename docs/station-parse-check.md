# Station parse check (optional live validation)

**Audience:** coding agents and humans validating PyBog-generated `.bog` archives before they are trusted on a real deployment.

**Scope:** This document defines a **validation ladder** and an **optional, human-in-the-loop** “live station parse check.” Nothing here runs automatically in CI. The live check is always a **conversation** with the human who owns Workbench and the station.

Related: [https://bbartling.github.io/pybog/build-verification.html](https://bbartling.github.io/pybog/build-verification.html), [station_checks README](../examples/station_checks/README.md), [`AGENTS.md`](../AGENTS.md).

---

## Validation ladder (run in order)

| Step | What | Proves | Automated in repo? |
|------|------|--------|---------------------|
| **1** | **Builder link-type validation** | `add_link` uses known slots and compatible `Status*` types (`bog_builder.type_maps`). Station packs may set `strict_link_validation=True`. | Yes (`pytest`, any script that builds a graph) |
| **2** | **Pack handle + link checks** | For multi-bog packs: disjoint `handle_base`, unique handles in combined archives, `bog_inspect` clean. See `examples/station_checks/` tests. | Yes (`pytest tests/test_station_checks.py`, `tests/test_station_checks_regression.py`) |
| **3** | **BogCheck decode** | Archive decodes under Niagara `nre` with installed modules. | Manual / local (`tools/bogcheck`; not in CI) |
| **4** | **Optional live station parse check** | Station **starts** and **activates links** with no SEVERE link errors. | **No** — human conversation only; see below |

Steps 1–3 can pass while step 4 still fails (for example cross-bog handle collision before disjoint bases were used, or behavior only visible at link activation).

**BogCheck PASS = decodes, not runs.**  
**Station-verified** = step 4 pass on a **throwaway** station the human named.

### Recorded live parse check (station_checks pack)

On **2026-12-07**, `examples/station_checks/bogs/station_checks_all.bog` was imported into a live **Niagara 4.15** Workbench station. **Application Director was silent** (no link activation or type errors). That confirms step 4 **parse/link activation** for the combined pack on that build.

**Not verified:** commissioning-time behavior in the README results tables (PID integral units, reset action effect, oneshot timing, lead/lag units, select index mapping, etc.) remains empty until a human records observations.

---

## Step 4: Optional live station parse check (conversation only)

After generating or changing `.bog` files, the agent **asks** the human whether they want a true station check. **Do not** start stations, import archives, or save into a station without explicit human approval.

### When the check is **unavailable** (not failed)

Treat as **unavailable**, not failure, when:

- The human has no Workbench / Niagara install on the machine they use for checks.
- The human declines the check or has no time.
- No throwaway station name and `<NiagaraHome>\bin` location were confirmed.

Record “live check: not run (unavailable)” in project notes or the relevant README results table.

### What the agent tells the human

Most users run **Niagara 4 Workbench** on a laptop with a **local** station process. The live check confirms that links **activate** at station start—the same class of messages shown in **Platform → Application Director** when a station boots.

### What the agent must ask (before any station action)

Use or adapt the [prompt template](#copy-paste-prompt-for-the-human) below. Collect:

1. **Consent** — “Do you want an optional live station parse check on these `.bog` files?”
2. **Station identity** — Exact **station name** to use, and confirmation it is a **throwaway / test** station (**not** production or a customer site).
3. **Niagara install** — Path to the install’s **`bin`** folder (so `station.exe` is `<NiagaraHome>\bin\station.exe`). Generic placeholder only in docs; the human supplies their actual path in chat.
4. **Method** — (a) Human imports in Workbench and pastes Application Director output, or (b) Human explicitly permits the agent to run `station.exe` on a **copy** of that throwaway station.

### Hard rules for agents

| Rule | Detail |
|------|--------|
| **No production** | Never write to, restart, or import into a **production** or **customer** station. |
| **Named station only** | Never touch a station the human did not name and confirm as disposable. |
| **No silent save** | Never save into a station database or commission folders without an explicit **yes**. |
| **Human gate** | Step 4 is optional; asking is mandatory after generating bogs intended for station use. |
| **Record results** | Put pass/fail/unavailable and salient log lines into the README results tables (e.g. `examples/station_checks/README.md`) when the human ran a check for that pack. |

### Method (a): Human imports and pastes logs

1. Human opens **Workbench**, connects to the **named throwaway** station (or starts it from Workbench).
2. Human imports the `.bog`(s) under test (one file, then all together if applicable).
3. Human copies **Application Director** output after start / import (including link activation).
4. Agent greps pasted text for [failure strings](#failure-strings-link-activation) and reports per file and combined import.

### Method (b): `pybog station-check` on a throwaway bench (human permission only)

**Status: EXPERIMENTAL** — see [station-behavior-check.md](station-behavior-check.md). Replays build I/O over the station web interface and writes machine-readable evidence. Requires `--execute`, `--throwaway-station`, and licensed web/BOX on a **disposable** local station. Default is dry-run only.

### Method (c): Agent runs `station.exe` (human permission only)

**Status: UNTESTED** — no scripted automation in this repository has been proven on all platforms; treat as experimental even with permission.

1. Human confirms **throwaway station name** and **`<NiagaraHome>\bin`**.
2. Human confirms the agent may start a **copy** of that station (not production).
3. Agent (or human) ensures the `.bog` under test is imported into that copy’s configuration as the human directs.
4. Run for a **fixed** capture window, for example:

   ```text
   <NiagaraHome>\bin\station.exe <stationName>
   ```

   Capture **stdout/stderr** (same stream family as Application Director for many installs).
5. Grep capture for `SEVERE`, `Cannot activate link`, `Link propagate`, and [failure strings](#failure-strings-link-activation).
6. **Stop** the station process when the window ends or the human says stop.
7. Repeat for **each** `.bog`, then again with **all** relevant `.bog` files loaded together.
8. Report **pass** (no failure strings) or **fail** (list matching lines) per step.

Never leave a station process running unattended on the human’s machine without their agreement.

---

## Failure strings (link activation)

Any of these in Application Director or `station.exe` output during start / link activation mean **fail** for that import:

| Pattern | Typical meaning |
|---------|-----------------|
| `Unlike declaring types` | Link wired to wrong component or slot type (often handle collision across multiple `.bog` files). |
| `ClassCastException` | Source slot type does not match target (e.g. `BStatusBoolean` vs `BStatusNumeric`). |
| `Source slot does not exist` | `sourceSlotName` invalid on the resolved source component. |
| `Cannot activate link` | Link could not be activated at runtime. |
| `Link propagate` | Often appears in the same failure chain as activation errors. |
| `SEVERE` | Log level; investigate surrounding lines for link/type errors. |

Clean pass: no lines matching the above during boot/link activation for that import scenario.

---

## Copy-paste prompt for the human

Agents may send this verbatim (fill in the bog list):

```text
The .bog file(s) are ready for offline checks (pytest / BogCheck). An optional live station parse check is the only way to confirm links activate at station start.

Do you want to run that check now? Most people use Niagara 4 Workbench on a laptop.

If yes, please confirm:
1. The exact station name to use, and that it is a throwaway/test station — not production or a customer site.
2. The path to your Niagara install's bin folder (where station.exe lives).
3. Whether you will:
   (a) import the bog(s) in Workbench and paste Application Director output here, or
   (b) allow me to start station.exe on a throwaway copy you name, with console output captured for a short fixed time.

Bog(s) under test:
- <list paths, e.g. examples/station_checks/bogs/station_checks_all.bog>

I will not import, save, or restart any station unless you explicitly confirm the name and that it is disposable.

If you do not have Workbench/Niagara locally, we skip this step (unavailable, not failed).
```

---

## Where this fits in the repo

| Artifact | Role |
|----------|------|
| `pytest` + `ruff` | Steps 1–2 for code and station-check pack |
| `tools/bogcheck` | Step 3 |
| This doc + human chat | Step 4 |
| `examples/station_checks/README.md` | Record timing/behavior results after live or Workbench observation |

See also [Lessons from the first station import](https://bbartling.github.io/pybog/build-verification.html#lessons-from-the-first-station-import).