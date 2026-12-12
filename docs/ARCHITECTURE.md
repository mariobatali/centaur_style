# Centaur T3 Orchestration — Architecture

**Gemini (Antigravity), OpenAI (Codex), Claude, and OMP (`oh-my-pi`)** share one portable rulebook and six skills across both **Windows T3 Code** and **Linux compute servers**.

![T3 Orchestration Constellation Architecture](architecture.svg)

## Stack at a Glance

| Node | Models / Runtime | Purpose | Source |
|---|---|---|---|
| **Shared Core** | `core/FLOW.md` (≤ 10 KB), 6 skills, `centaur bootstrap` | One synced rulebook + portability spine across `~/.gemini`, `~/.codex`, `~/.claude`, and `~/.omp`. | [`core/FLOW.md`](../core/FLOW.md), [`bootstrap.py`](../centaur_t3/bootstrap.py) |
| **1 · Conductor** | `gemini-4-neon (high)` or Partner Lead | Plans, picks AMS topology, runs `ams-debate`, holds final verdict. | [`skills/ams-debate/SKILL.md`](../skills/ams-debate/SKILL.md) |
| **2 · Builders** | `gpt-6.2-sol` (`medium`, `high` for tricky slices) · `gpt-6.2-astra` (`high`, escalation only) | Parallel coding, `REVISE` fixes, and large scans in isolated git worktrees. | [`core/FLOW.md`](../core/FLOW.md) |
| **3 · Independent Judge** | Fresh model family, with `gpt-6.2-sol` (`high`) for Codex review of Gemini diffs | Audits raw diffs, reruns checks, and flips a boundary before merge. | [`skills/ams-judge/SKILL.md`](../skills/ams-judge/SKILL.md) |
| **4 · Visual & Local Gate** | `centaur sys1` (`Ollama gemma4:12b`) → `terra-6.1` / Claude + `extract-taste` | Local multimodal pre-filter (abstains on weak logprobs) + A/B visual critique. | [`sys1.py`](../centaur_t3/sys1.py) |
| **5 · Recursive Hillclimb** | `harness-rsi` + Git-tracked hillclimb ledger | Freezes baselines, tests proposals blind, promotes only proven `KEEP` wins. | [`skills/harness-rsi/SKILL.md`](../skills/harness-rsi/SKILL.md) |

## Project Memory

Memory is git-only. Durable taste rules, lessons, and decisions live in each repo's `AGENTS.md` and commit history. Agents catch up with `t3_thread_search`, `t3_thread_read`, and `git log`.

An optional [private wiki](WIKI.md) holds sourced history. The CLI reads Markdown on demand and ranks individual bullets within the selected project and shared pages. Only the private overlay supplies machine-specific lookup instructions.

## Audit boundaries

- `check` reports missing prerequisites, malformed profile input, configured wiki drift, rule drift, skill links and theme assets. The optional loopback Ollama probe checks availability without inference. It does not test provider quotas, upstream freshness or live model quality.
- Global writes require a primary checkout when git metadata is present. Rule sync validates every target before writing, then replaces each file atomically. A later filesystem error can leave some providers updated. Correct the cause and rerun sync and check.
- Skill sources and the active profile are trusted configuration. The installer checks the manifest and declared names. It does not sandbox upstream skill content. Skill links and theme copies are separate operations with no global rollback. Review upstream changes before using `sync-skills --update`.

## Day-to-Day Commands (Windows & Linux)

```bash
# Audit rules, six skills, and theme assets when configured
uv run centaur check

# Run an optional visual pre-filter using Ollama
uv run centaur sys1 --image screenshot.png --noul "Is the text legible?"
```
