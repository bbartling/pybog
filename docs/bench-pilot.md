# PyBog bench pilot

Use a Windows computer with licensed Niagara and a disposable local test station isolated from equipment. No GitHub account, AI assistant, Docker, or Python is needed for a prebuilt test pack. If you only have a customer station, skip the station portion.

## 1. Check the file

Extract the verified pack into a new folder. Review the included scripts and follow your IT policy. If the scripts are blocked, record that and stop. The checker requires a compatible local Niagara installation with its Java build tools and modules.

Open PowerShell in that folder. Substitute your actual Niagara installation path.

```powershell
.\Test-PyBogNiagara.ps1 -NiagaraHome 'C:\Niagara\Niagara-4.15' -TestPack .
```

The checker reads the archives using your local Niagara runtime. It does not start a station. Read `niagara-out/niagara-report.json`. If decode fails or is unavailable, send the report template with the reason and skip import. Never send the raw JSON or a full log.

## 2. Look at the wiresheet

After a successful decode, open the file locally in Workbench. Check for missing types, disconnected wires, unreadable labels, blocks on top of one another and notes hiding wires. Record exactly what you saw.

## 3. Watch link activation

Only on your authorized, isolated bench, open **Platform → Application Director** for the disposable local station. Keep its output visible in one tab or window. In a second, import one test folder into an empty test location. Watch the output during import and station startup. Record the observation window and any relevant messages, especially `SEVERE`, `Cannot activate link`, `Link propagate` or `ClassCastException`. Viewing a local file alone does not exercise station links. Leave station results as NOT RUN if you skipped this step.

## 4. Optional exhaust-fan check

Use simulated inputs only. With occupancy true, move the temperature through 75, 79, 77 and 75 °F. Expect OFF, ON, ON and OFF. Then set occupancy false at 79 °F and expect OFF. Record actual outputs separately from expected values. End the bench session and discard the test copy.

## 5. Send one short report

Open `FEEDBACK.md` in Notepad, or ask your agent to complete it. A failed setup is useful feedback too. Replace identifying information with generic labels. Send the reviewed Markdown by email to the person who provided the pack, by [Discord](https://discord.gg/qjT3w9y3pu), or through a [GitHub issue](https://github.com/bbartling/pybog/issues/new). Never send customer files, station backups, raw logs, credentials, license files, hostnames, addresses or unredacted screenshots.
