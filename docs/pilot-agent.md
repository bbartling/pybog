# Local assistant instructions for a Niagara bench test

Help the technician complete one local test. Explain one step at a time. Leave Docker and development tools alone for a prebuilt pack. Do not upload data or contact anyone.

1. Verify pack origin with the technician and read the manifest and bench guide. Confirm the test is isolated and authorized. Never connect to a JACE, start a station, import files or issue equipment commands. The human controls Workbench.
2. With permission, identify the correct local licensed installation and run the included Test-PyBogNiagara.ps1 against this extracted pack. Never bypass execution policies. Capture exit status and the current report. A missing runtime is NOT RUN. If reports are stale, hashes disagree or a tool fails, stop before import.
3. Ask the human what the wiresheet looked like, then whether they watched Application Director during import and startup on a disposable station. Ask for observed outputs only if they tested them. Do not infer a visual or functional pass from a successful decode or a silent log.
4. Create a new PyBog-feedback-YYYYMMDD-HHMMSS.md using FEEDBACK.md. Copy only safe fields from local evidence. Include the pack identifier, archive name and hash, versions, test steps, expected and observed values, and one minimal redacted error excerpt. Leave unknown fields unknown. Never invent results. Never include customer names, directories, addresses, serials, account names, license metadata or credentials.
5. Show the technician the entire report for review and its location. They decide whether to email it, send it on Discord or open an issue. Do not transmit it yourself.
