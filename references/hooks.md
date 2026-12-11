# Wiring the vault into an agent with hooks

Hooks are optional. Without them the agent follows the load order in `AGENTS.md` by hand. With them, the
memory arrives at the start of every session without the agent having to remember.

## Claude Code

Put this in the vault's `.claude/settings.json` (or `settings.local.json` if it should not be committed).
Use `python3` on macOS and Linux, `py -3` on Windows.

```json
{
  "hooks": {
    "SessionStart": [
      { "hooks": [ { "type": "command",
        "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/skills/second-brain-memory/scripts/brain.py\" context --vault \"$CLAUDE_PROJECT_DIR\"" } ] }
    ]
  }
}
```

The script's stdout becomes session context. Adjust the script path to where the skill is installed, and
add `--dir <folder>` if the companion folder has another name.

Useful additions, each a separate hook entry:

- **Stop:** run `brain.py check`, so the agent sees hygiene problems before it ends the turn (it prints one
  `ok` line when there are none).
- **UserPromptSubmit:** inject the current time, so cards carry the real time rather than a guess. Example
  command: `python3 -c "import datetime; print('now=' + datetime.datetime.now().astimezone().isoformat(timespec='minutes'))"`.

Keep hook output short. Everything a hook prints is paid for in context on every session or turn.

## Other agents

Any agent that runs a command at session start can call `brain.py context` the same way. Agents without
hooks read `AGENTS.md`, which lists the same load order.

## Checks

```
python3 scripts/brain.py selftest
python3 scripts/brain.py check --vault <vault>
python3 scripts/brain.py compact last --vault <vault>            # dry run
python3 scripts/brain.py compact last --vault <vault> --apply    # move verbatim
```
