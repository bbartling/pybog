# PyBog volunteer testing

These are bench previews for the planned 0.4.0 release. The compiler is pinned to 93b26cf, which reports package version 0.3.1. The Windows launcher includes subsequent preview fixes. No GitHub sign-in is needed.

- [Niagara bench ZIP](https://raw.githubusercontent.com/bbartling/pybog/develop/pilot/PyBog-ExhaustFan-Bench.zip) includes the exhaust fan file, BogCheck source, instructions and a report template. Use a licensed Windows installation with Java build tools and an isolated disposable station. No Docker or AI required.
- [Windows compiler ZIP](https://raw.githubusercontent.com/bbartling/pybog/develop/pilot/PyBog-Windows-Preview.zip) includes the local agent workflow and the pinned image manifest. Docker Desktop runs the compiler. Licensed Niagara stays on the host.

Verify the [ZIP checksum](SHA256SUMS), extract to a new folder and read OPEN-FIRST.txt before running scripts. Follow your IT policy. This pilot needs validation on Windows Docker Desktop and licensed Niagara. Never import a test file into a customer station or connect it to equipment.

## Send one Markdown file

For a bench test, fill out FEEDBACK.md in Notepad or ask your local AI assistant to follow AGENTS.md. Report the headless decode, wiresheet appearance, Application Director messages during import and startup, and observed outputs separately. A successful decode alone tells us nothing about station behavior.

For a setup failure, include the pack name, operating system and software versions, steps, expected result, actual result, exit code and a short redacted error excerpt. Leave unperformed checks as NOT RUN.

Review the file. Remove installation paths, site details, network identifiers, license information and credentials. Never send full logs or station backups. Reply by email to the pilot organizer, send the file on [Discord](https://discord.gg/qjT3w9y3pu), or [open an issue](https://github.com/bbartling/pybog/issues/new).
