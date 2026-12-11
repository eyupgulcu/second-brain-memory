# second-brain-memory

Give an agent durable, source-linked memory inside a plain markdown vault: a session-start load order with
size budgets, one-line dated rules (global or project-scoped, with a detail file), per-session cards that
parallel sessions do not overwrite, threads, source-linked knowledge notes with an index, receipts, and
verbatim archiving that copies decisions into an append-only log.

An agent skill in the Claude Code / Agent Skills format (`SKILL.md` with YAML frontmatter). Part of a small
set of original skills: see [agent-skills](https://github.com/eyupgulcu/agent-skills) for the others.

## What changed in v2

v1 described the files. v2 adds what a month of daily use taught:

- **Size budgets.** Always-loaded files have character limits; past them the loader clips and rules stop
  being followed. `brain.py context` loads within budget and warns.
- **Rules stay one line.** Reasons move to `Rules-detail.md`; project rules live in the project with a
  `[scope: p]` pointer; ✓/✗ examples only where the mistake is easy to make.
- **Parallel sessions.** Each card carries a session id; a session rewrites only its own card and defers
  archiving while others run.
- **Archive, never delete.** `brain.py compact` moves old entries verbatim, verifies the archive before
  trimming, and copies `Decided:` lines to `Decisions.md`.
- **Search before asking**, and subagent summaries count as untrusted data.
- **Knowledge index** and optional connection notes; receipts written last.
- **Hooks** for Claude Code and other agents: `references/hooks.md`.

## Install

```
git clone https://github.com/eyupgulcu/second-brain-memory ~/.claude/skills/second-brain-memory
```

On Windows, clone into `%USERPROFILE%\.claude\skills\second-brain-memory`. For a single vault, clone into
`<vault>/.claude/skills/second-brain-memory`. The skill loads when a task matches its description.

## Requirements

Python 3.8+ for `scripts/brain.py` (standard library only). The conventions work without it.

```
python3 scripts/brain.py selftest
```

## License

MIT, see `LICENSE`.

## Türkçe

Düz markdown kasa içinde kalıcı, kaynak bağlantılı ajan hafızası. v2: dosya boyut bütçeleri, tek satırlık
tarihli kurallar (genel / proje kapsamlı, gerekçe ayrı dosyada), paralel oturumların birbirini ezmediği
oturum kartları, açık konular, kaynaklı bilgi notları ve dizini, makbuzlar, kararları ayrı deftere kopyalayan
kelimesi kelimesine arşivleme. `scripts/brain.py` yalnız standart kütüphane kullanır. SKILL.md İngilizcedir.
Kurulum: depoyu `~/.claude/skills/second-brain-memory` klasörüne klonlayın.
