# `centaur-t3`: Cross-Platform Tern, T3 Code & OMP Control Plane

`centaur_t3` is a pure-Python (`uv`, stdlib-only) control plane for **Tern**, **Windows T3 Code**, and **Linux compute servers with OMP (`oh-my-pi`)**. It unifies global agent rules, six cross-provider skills, git-only sourced wiki recall, and local System-1 (`gemma4:12b`) gating across Antigravity (Gemini), Codex (GPT), Claude, and OMP.

![Centaur Flow Runtime Architecture](docs/architecture.svg)

*See [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) for both architecture diagrams (control-plane sync and 3-family runtime loop) plus day-to-day commands.*

## Repository Layout
- `centaur_t3/`: Python package & `centaur` CLI (`uv run centaur ...`)
- `core/FLOW.md` & `core/skills.json`: 100% portable rules & 6-skill manifest
- `skills/`: 3 local AMS skills (`ams-debate`, `ams-judge`, `harness-rsi`)
- `profiles/example-windows/`: Generic Windows Tern / T3 Code profile template
- `profiles/linux-server/`: Headless Linux + OMP (`oh-my-pi`) overlay
- `docs/`: [`ARCHITECTURE.md`](./docs/ARCHITECTURE.md), [`PLAYBOOK.md`](./docs/PLAYBOOK.md), [`WIKI.md`](./docs/WIKI.md), and vector figures ([`control_plane_sync.svg`](./docs/control_plane_sync.svg), [`architecture.svg`](./docs/architecture.svg))
- `tests/`: unit tests (`uv run python -m unittest discover -s tests -v`)

## Quickstart: Windows (T3 Code)
1. Install **Git**, **uv**, and **T3 Code**. Install **Ollama** with `gemma4:12b` for the optional `sys1` gate.
2. Clone `https://github.com/mariobatali/centaur_t3.git` into your workspace and run:
   ```powershell
   uv sync
   uv run centaur bootstrap --profile example-windows
   ```
3. Audit anytime:
   ```powershell
   uv run centaur check
   ```

## Private Machine Profiles
Keep machine-specific paths, project manifests, and themes out of this repo:
- **Local gitignored override:** copy `profiles/example-windows` to `profiles.local/<your-machine>/` and set `CENTAUR_PROFILE=<your-machine>`.
- **External private repo:** point `CENTAUR_PROFILES_DIR` at a directory in your own private config repo (lookup order: `$CENTAUR_PROFILES_DIR/<profile>` → `profiles.local/<profile>` → `profiles/<profile>`).

## Quickstart: Linux Compute Server + OMP (`oh-my-pi`)
1. Install **Git** and **uv**. For the optional integrations, install **omp** for agent use or **Ollama** with `gemma4:12b` for `sys1`.
2. Clone `https://github.com/mariobatali/centaur_t3.git` and run:
   ```bash
   uv sync
   uv run centaur bootstrap --profile linux-server
   ```
   - Headless-safe: automatically skips T3 Desktop theme assets when `~/.t3/userdata` is absent.
   - Syncs user rules to `~/.omp/agent/AGENTS.md` and links skills in `~/.omp/agent/skills` whenever `~/.omp` or `omp` is present.

## Project Memory

Memory is git-only. Keep durable taste rules, lessons, and decisions in each repo's `AGENTS.md` and commit history. Use `t3_thread_search`/`t3_thread_read` (T3), `delegate_status` (Tern), and `git log` to catch up. The `harness-rsi` skill defines the repo-local hillclimb ledger.

For a private, searchable [Markdown wiki](docs/WIKI.md), put its directory path in the active profile's `wiki.path`. The CLI reads files directly. It needs no database, model, or background process.

## Common Commands
```bash
uv run centaur check                  # read-only audit of rules, skills, theme and configured wiki
uv run centaur wiki brief --project demo "build cache"
uv run centaur wiki lint
uv run centaur sync-rules             # install core/FLOW.md + profile overlay for Claude, Gemini, Codex, and OMP
uv run centaur sync-skills [--update] # link 6 skills (symlinks on POSIX, junctions on Windows)
uv run centaur sys1 --image screenshot.png --noul "Is the text legible?"
```

## Changelog

- **1.1.0** — Removed Hindsight. Memory is git-only.
