"""Cross-provider global rules composer and installer."""

from __future__ import annotations

import re
import tempfile
import shutil
from pathlib import Path

from centaur.paths import (
    check_not_linked_worktree,
    detect_profile,
    get_home,
    get_profile_dir,
    get_repo_root,
    get_toolchains_root,
    get_workspace_root,
    omp_installed,
)

MARKER_PATTERN = re.compile(
    r"<!--\s*(T3_FLOW|CENTAUR_T3|CENTAUR):BEGIN\b[^\r\n]*?-->.*?<!--\s*\1:END\s*-->",
    re.DOTALL,
)
MARKER_TOKEN = re.compile(r"<!--\s*(?:T3_FLOW|CENTAUR_T3|CENTAUR):(?:BEGIN|END)")


def compose_rules(
    profile: str | None = None,
    repo_root: Path | None = None,
    home: Path | None = None,
) -> tuple[str, str]:
    """Compose core/FLOW.md + optional profile overlay.md with resolved variables.

    Returns (resolved_profile_name, full_marker_block).
    """
    r_root = (repo_root or get_repo_root()).resolve()
    home_dir = home or get_home()
    prof = detect_profile(profile, repo_root=r_root, home=home_dir)

    flow_path = r_root / "core" / "FLOW.md"
    if not flow_path.is_file():
        raise FileNotFoundError(f"Missing core rules file: {flow_path}")

    parts = [flow_path.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip()]
    prof_dir = get_profile_dir(prof, repo_root=r_root)
    if prof_dir is not None:
        overlay_path = prof_dir / "overlay.md"
        if overlay_path.is_file():
            parts.append(overlay_path.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip())

    workspace_root = str(get_workspace_root(r_root))
    toolchains_root = str(get_toolchains_root(r_root))
    profile_dir_str = str(prof_dir) if prof_dir is not None else str(r_root / "core")

    body = "\n\n".join(parts)
    if MARKER_TOKEN.search(body):
        raise ValueError("Unexpected rule markers inside core or overlay")
    body = (
        body.replace("{{WORKSPACE_ROOT}}", workspace_root)
        .replace("{{TOOLCHAINS_ROOT}}", toolchains_root)
        .replace("{{PROFILE_DIR}}", profile_dir_str)
    )

    begin = (
        f"<!-- CENTAUR:BEGIN generated from centaur (profile: {prof}); "
        f"edit core/FLOW.md or profiles/{prof}/overlay.md, then run uv run centaur sync-rules -->"
    )
    end = "<!-- CENTAUR:END -->"
    block = f"{begin}\n{body}\n{end}"
    return prof, block


def get_rule_targets(home: Path | None = None) -> list[Path]:
    """Return the user-level rule files, including OMP when installed."""
    home_dir = home or get_home()
    targets = [
        home_dir / ".claude" / "CLAUDE.md",
        home_dir / ".gemini" / "GEMINI.md",
        home_dir / ".codex" / "AGENTS.md",
    ]
    if omp_installed(home_dir):
        targets.append(home_dir / ".omp" / "agent" / "AGENTS.md")
    return targets


def apply_marker_block(existing: str, block: str) -> str:
    """Replace an existing CENTAUR (or legacy T3_FLOW / CENTAUR_T3) marker block, or append cleanly."""
    normalized = existing.replace("\r\n", "\n")
    if MARKER_TOKEN.search(normalized):
        if len(MARKER_TOKEN.findall(normalized)) != 2 or not MARKER_PATTERN.search(normalized):
            raise ValueError("Malformed or duplicate rule markers")
        return MARKER_PATTERN.sub(lambda _m: block, normalized)
    if normalized.strip():
        return normalized.rstrip() + "\n\n" + block + "\n"
    return block + "\n"


def sync_rules(
    check: bool = False,
    profile: str | None = None,
    repo_root: Path | None = None,
    home: Path | None = None,
) -> int:
    """Install or check composed rules across all provider rule files.

    Returns 0 if all targets are current/updated, 1 if check=True and any target drifted.
    """
    prof, block = compose_rules(profile=profile, repo_root=repo_root, home=home)
    if not check:
        check_not_linked_worktree((repo_root or get_repo_root()).resolve())
    changes = []
    for target in get_rule_targets(home=home):
        if target.is_symlink() or target.is_junction() or (target.exists() and not target.is_file()):
            raise ValueError(f"Expected regular rules file: {target}")
        old = target.read_text(encoding="utf-8").replace("\r\n", "\n") if target.is_file() else ""
        try:
            new = apply_marker_block(old, block)
        except ValueError as exc:
            raise ValueError(f"{target}: {exc}") from exc
        if new == old:
            print(f"current   {target} (profile: {prof})")
            continue
        changes.append((target, new))

    for target, new in changes:
        if check:
            print(f"OUTDATED  {target} (profile: {prof})")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            staged = Path(temp.name)
        try:
            staged.write_text(new, encoding="utf-8", newline="\n")
            if target.exists():
                shutil.copymode(target, staged)
            staged.replace(target)
        finally:
            staged.unlink(missing_ok=True)
        print(f"updated   {target} (profile: {prof})")

    return int(check and bool(changes))
