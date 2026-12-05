# Conversational agent workflow

You can prototype wire sheets by uploading this repository to a coding agent (e.g. ChatGPT Agent mode), describing the control sequence in natural language, and iterating until a valid `.bog` is produced.

![Agent mode in ChatGPT](https://raw.githubusercontent.com/bbartling/pybog/develop/snips/agent_mode_snip.png)

## Typical flow

1. **Upload** a zip of the project (or point the agent at the repo). The agent inspects `examples/` and the builder API.
2. **Describe** the sequence — setpoints, deadbands, equipment count, modes, etc. Specificity improves results.
3. **Iterate** — the agent writes a script using `BogFolderBuilder`, runs it, reads tracebacks, and fixes errors until `save()` succeeds.
4. **Download** the `.bog` and import it into Niagara Workbench for review.

Advantages for quick experiments: no local Python setup required in the chat environment, fast iteration in conversation.

## Agent flow (diagram)

```mermaid
flowchart TD
  start([Start chat session]) --> upload[User uploads pybog zip]
  upload --> describe[User describes desired control logic]
  describe --> init[Agent extracts context files and builder]
  init --> iterate{{Is first attempt?}}

  iterate -- Yes --> gen[Agent generates Python script]
  iterate -- No  --> fix[Agent repairs script using previous code and traceback]

  gen --> write[Write script to sandbox]
  fix --> write

  write --> run[Execute script and build .bog]
  run --> success{Run ok and file created?}

  success -- Yes --> done[Present download link\nExit]
  success -- No  --> cap[Capture error/traceback]
  cap --> retry{Attempts < max allowed?}
  retry -- Yes --> incr[Update attempt count and context]
  incr --> iterate
  retry -- No --> fail[Report failure\nExit]
```

## Tips

- **Be specific** about setpoints, deadbands, and equipment roles.
- **Validate in Workbench** after download; adjust links or priorities as needed.
- Regenerate [LLM context bundles](llm-context.md) if you add examples the agent should see.

For local, reproducible builds, prefer editable install + pytest as in [installation-and-examples.md](installation-and-examples.md).