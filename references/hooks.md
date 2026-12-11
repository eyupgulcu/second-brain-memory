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
- **UserPromptSubmit:** `brain.py prompt-hook --vault "$CLAUDE_PROJECT_DIR"` prints the current time (so
  cards carry the real time) and up to five vault passages that match the prompt, within `--budget` chars
  (default 3000). This is what stops the agent from asking again about things already discussed. It scans
  the markdown on every prompt; expect well under a second for a few thousand notes.

Keep hook output short. Everything a hook prints is paid for in context on every session or turn.

## Scheduled sync

- macOS / Linux cron, every 15 minutes: `*/15 * * * * cd <vault> && python3 <skill>/scripts/brain.py sync`
- Windows: a Task Scheduler task running `py -3 <skill>\scripts\brain.py sync --vault <vault>`.

## Using it from a phone

The vault needs a machine that runs Python, so a phone alone works through a cloud agent:

1. Put the vault in a private GitHub repository, with this skill in `.claude/skills/second-brain-memory`
   and the hooks in `.claude/settings.json` (paths relative to `$CLAUDE_PROJECT_DIR`).
2. Open Claude Code from the Claude mobile app (or claude.ai/code) on that repository. The session runs in
   a cloud sandbox with Python and git, so hooks and `brain.py` work as on a computer.
3. Cloud sessions usually commit to a branch; merge it on GitHub (the app or the site) so the next session
   starts from the updated memory.
4. To read notes on the phone, any markdown app that syncs with git works (for example Obsidian with a
   git plugin).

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
