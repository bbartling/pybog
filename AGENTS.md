# Agent instructions (PyBog)

Primary API and workflow rules for coding agents live in **`context/kitControlIntrol.txt`** and **`docs/ai-agent-workflow.md`**.

**Validating `.bog` files (required reading after generating archives):** [`docs/station-parse-check.md`](docs/station-parse-check.md) — validation ladder and **optional live station parse check** (human conversation only). BogCheck / headless decode: [`docs/headless-validation.md`](docs/headless-validation.md).

## Archive handles and multi-file import

- Each component gets a station-wide handle (`h:` ord in links). If several `.bog` files will live in **one** station folder, handles must be **unique across all of them** (use `BogFolderBuilder(..., handle_base=index * 0x1000)` or a single combined archive such as `examples/station_checks/bogs/station_checks_all.bog`).
- Reusing `h:1`…`h:N` in every file causes links to resolve to **other files' components** after multi-import. Symptoms: `Unlike declaring types`, `ClassCastException`, `Source slot does not exist` at link activation.

## Links and verification

- Every `add_link` must pass slot-name validation and type compatibility via `bog_builder.type_maps`. Use `strict_link_validation=True` on builders meant for station deployment packs; pass `converter_type=` when bridging StatusBoolean ↔ StatusNumeric intentionally.
- **BogCheck PASS** (and `bog_inspect` clean) means the archive **decodes** under `nre`; it is **not** proof the logic **runs** on a station.
- A `.bog` is **station-verified** only after the optional live parse check in [station-parse-check.md](docs/station-parse-check.md) passes on a **human-named throwaway** station (zero link-activation failure strings). If the human has no Workbench, mark the check **unavailable**, not failed.
- After generating bogs, **ask** the human if they want that live check; use the prompt template in `station-parse-check.md`. Never start or save into a station without explicit consent and a confirmed disposable station name.

## Owner-confirmed kitControl semantics (station)

- **`kitControl:LoopPoint.resetIntegral`** is an **action** slot (`<a n="resetIntegral" f="L"/>`), not a data input. Link boolean sources to `resetIntegral`, not `reset`.
- **`kitControl:NumericSelect`**: `select` value **N** picks the **Nth letter input** (`1` → `inA`, `2` → `inB`, …). Owner confirmed on station.
- **`kitControl:Counter`**: the **`clear`** action resets the count to **0** (not a slot named `reset`). Owner confirmed on station.

## Do not

- Use anything but public kitControl documentation, Workbench-saved sample bogs, black-box BogCheck results and owner station checks of pybog-generated bogs (documented results) as a source for Niagara behavior.
- Put anything that identifies a deployment or a sponsor (site names, hostnames, addresses) in generated archives or docs.