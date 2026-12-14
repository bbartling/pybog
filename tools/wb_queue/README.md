# Workbench queue tooling

Build stock-saveable CDL / ASHRAE G36 `.bog` archives into the local working tree
`%USERPROFILE%\Documents\bogs-final` (override with env `BOGS_FINAL`), then run
HandleAudit + optional Niagara BogCheck (`nre` decode).

| Script | Role |
| --- | --- |
| `run_all_cdl_ashrae.py` | **Full runner** — elementary + official G36 + composed + punchlists |
| `build_all_packets.py` | Timing punchlists only |
| `build_massive_wb_batch.py` | All stock-saveable elementary / G36 / composed |
| `bogcheck_nre.py` | Niagara BogCheck helper (timestamped logs under `%TEMP%\bogcheck\runs\`) |
| `handle_audit.py` | Fail when archives share Niagara `h:` handles |

```powershell
cd C:\Users\ben\Documents\pybog
python tools\wb_queue\run_all_cdl_ashrae.py
python tools\wb_queue\run_all_cdl_ashrae.py --no-bogcheck
```

Shims under `Documents\bogs-final\` call the same scripts so existing paths keep working.

Default Niagara product home: `C:\JENEsys\JENEsys-ProBuilder-N4.15.3.28` (not the user `Niagara4.15\JENEsys` stations folder).
