---
name: workspace-health
description: >-
  Run a read-only weekly workspace health, storage, git, toolchain, and
  bloat-prevention checkup across a multi-repo agent workspace, producing a
  compact PASS/WARN/FAIL scorecard and copy-paste remediation commands without
  deleting or mutating files automatically.
---

# Weekly Workspace Health Check

Fast, non-destructive weekly audit for multi-repo agent workspaces. Always run **read-only** first; never prune worktrees, delete caches, or push repos without explicit owner approval.

## When to run
- Weekly maintenance (`"run workspace-health"` or via `/schedule`).
- After finishing a heavy multi-worktree sprint or milestone.
- Whenever system disk headroom drops below 30% free or builds feel sluggish.

## Step 1: Discover local ops scripts & run read-only diagnostics
Locate the workspace root (current directory or parent multi-repo root) and run any installed diagnostic scripts **read-only**:

1. **Toolchain & workspace doctor** (if `agi_config/doctor.ps1` or `doctor.ps1` exists):
   - Run `pwsh -NoProfile -File <path-to-doctor.ps1>` (or equivalent shell doctor on Linux/macOS).
   - Flag any `FAIL` or `WARN` lines (env/PATH drift, stale docs, loose git objects, profile issues).
2. **Centaur rules, skills & wiki sync** (if `centaur` CLI / `t3_orchestration` exists):
   - Run `uv run --directory <t3_orchestration> centaur check` and `centaur wiki lint`.
   - Flag any rule drift, missing/broken skill junctions, or expired wiki pages.
3. **Worktree & build-cache audit** (if `clean_workspace.ps1` exists):
   - Run read-only audit: `pwsh -NoProfile -File <path-to-clean_workspace.ps1> -Fast` (NEVER pass `-PruneWorktrees`, `-SweepTargets`, or `-CleanOrphans` automatically).
   - Flag worktree count `> 15` (WARN) or `> 40` (FAIL), orphaned build buckets, or stale incremental dirs.

## Step 2: Check drive headroom, scratch pileup & repo hygiene
Run read-only checks for the common bloat vectors:

1. **Drive headroom:** Check all mounted local volumes (Windows `Get-Volume`, Unix `df -h`).
   - System/OS drive (`C:` on Windows): **OK** `< 70%` used, **WARN** `70–80%`, **FAIL** `> 80%` (QLC SLC-cache cliff).
   - Build-cache & archive volumes: **WARN** `> 80%`, **FAIL** `> 90%`.
2. **Root clutter & stray scratch/capture dirs:**
   - Count top-level items in the workspace root (`<= 16` target; warn if exceeded or if unexpected folders, empty decoys, stray prototypes, or `v1`/`v2` sibling dirs appeared).
   - Check `_scratch/` folders older than 14 days, stray `"Claude outputs"` / `handoff_claude` folders, and any non-standard capture/video folders inside `target/` or `native/target/`.
3. **Active git repos (`status` & loose objects):**
   - For each active git repository in the workspace, check `git status -sb` (ahead/behind/dirty summary) and `git count-objects -v` (warn if loose objects `> 1000` or loose size `> 100 MiB`).
   - Verify no untracked personal/secret/export dumps (`*.csv`, `credentials.json`, `dashboard.html`, Takeout zips) are staged or tracked in public repos.
4. **Harness config & plugin drift (read-only):**
   - **Codex (`~/.codex/config.toml`):** flag off-panel model defaults or overlapping bundled browser/office plugins re-enabled under T3 ACP.
   - **Claude (`~/.claude/`):** flag orphaned `.tmp.*` plugin store files, and note cloud connectors if unexpected tools appear.
   - **OMP (`~/.omp/`):** flag dead extensions or off-panel model slots (when OMP is installed).
   - **Gemini (`~/.gemini/`):** flag stale backup folders.
5. **Autoloaded `.md` & skill manifest parity:**
   - Verify installed global skills across provider skill folders match `core/skills.json` and are listed in the global rules block (`core/FLOW.md`).
   - Confirm root item count stays `<= 16` with no stray prototypes or decoys polluting autoloaded `.md` discovery.

## Step 3: Present a compact scorecard
Output a tight, scannable table (≤ 25 lines total):

| Check | Status | Metric / Detail |
|---|---|---|
| System / Build / Archive disks | OK / WARN / FAIL | `% used` & `GB free` per drive |
| Toolchain & Centaur sync | OK / WARN / FAIL | `doctor` fails/warns, `centaur check`, `wiki lint` |
| Worktrees & build cache | OK / WARN / FAIL | active worktrees, orphan buckets, cache size |
| Git repos (dirty / unpushed / loose) | OK / WARN / FAIL | concise list of non-clean or loose-heavy repos |
| Scratch / capture / root clutter | OK / WARN / FAIL | root item count (`<= 16`), aged `_scratch/`, stray dirs |
| Harness config & plugin drift | OK / WARN / FAIL | Codex `config.toml`, Claude `.tmp.*`, OMP, Gemini backups |
| Autoloaded `.md` & skill parity | OK / WARN / FAIL | manifest vs installed skills vs `core/FLOW.md` list |

## Step 4: Offer exact copy-paste remediation (only if WARN/FAIL)
- If everything is `OK`: say `"Workspace healthy — no action needed."`
- If any check is `WARN` or `FAIL`: list **only** the targeted copy-paste cleanup commands (e.g., `clean_workspace.ps1 -PruneWorktrees -CreateArchiveTags`, `git gc --auto`, `uv cache prune`, `centaur sync-rules`) and ask before running any destructive/mutating command.
