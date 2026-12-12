"""Cross-platform 1-command bootstrap and unified --check auditor."""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
from pathlib import Path

from centaur_t3 import rules, skills, wiki
from centaur_t3.paths import (
    detect_profile,
    get_home,
    get_profile_dir,
    get_repo_root,
)


def _step(title: str) -> None:
    print(f"\n==> {title}")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_bootstrap(
    check: bool = False,
    profile: str | None = None,
    repo_root: Path | None = None,
    home: Path | None = None,
) -> int:
    """Install or audit the complete Centaur T3 environment."""
    r_root = (repo_root or get_repo_root()).resolve()
    home_dir = home or get_home()
    prof = detect_profile(profile, repo_root=r_root, home=home_dir)
    prof_dir = get_profile_dir(prof, repo_root=r_root)
    issues: list[str] = []

    # 1. Prerequisites
    _step(f"Checking prerequisites (profile: {prof})")
    has_git = shutil.which("git") is not None
    has_uv = shutil.which("uv") is not None
    print(f"  git: {'OK' if has_git else 'missing'} | uv: {'OK' if has_uv else 'missing'}")
    if not has_git:
        if check:
            issues.append("git missing")
        else:
            raise RuntimeError("Required tool 'git' not found on PATH.")

    if not has_uv:
        issues.append("uv missing")

    # Validate inputs before the first global write. Audits continue across failures.
    if not check:
        skills.read_manifest(r_root)
    try:
        root = wiki.configured_root(prof_dir)
        if root is not None:
            _step("Private Markdown wiki")
            if wiki.lint(root):
                issues.append("wiki needs review")
    except (OSError, ValueError) as exc:
        print(f"INVALID   {exc}")
        issues.append("invalid wiki")
    if issues and not check:
        print(f"Bootstrap stopped before sync: {', '.join(issues)}")
        return 1

    def audit(label, operation, **kwargs):
        try:
            if operation(check=check, repo_root=r_root, home=home_dir, **kwargs):
                issues.append(label)
        except (ValueError, RuntimeError, OSError) as exc:
            if not check:
                raise
            print(f"INVALID   {exc}")
            issues.append(label)

    # 2. Global rules
    _step("Global Centaur T3 rules (Gemini / Claude / Codex / OMP)")
    audit("global rules drift", rules.sync_rules, profile=prof)

    # 3. Cross-provider skills
    _step("Global skills (all installed providers)")
    audit("skills drift", skills.sync_skills)

    # 4. Profile theme assets (only if profile has theme/ and ~/.t3/userdata exists)
    t3_userdata = home_dir / ".t3" / "userdata"
    theme_src_dir = (prof_dir / "theme") if prof_dir is not None else None
    if theme_src_dir is not None and theme_src_dir.is_dir() and t3_userdata.is_dir():
        themes_dst_dir = t3_userdata / "themes"
        _step(f"T3 Code theme assets ({themes_dst_dir})")
        for src in sorted(theme_src_dir.iterdir()):
            if not src.is_file():
                continue
            dst = themes_dst_dir / src.name
            if themes_dst_dir.is_symlink() or themes_dst_dir.is_junction() or dst.is_symlink() or dst.is_junction():
                message = f"Refusing linked theme destination: {dst}"
                if not check:
                    raise ValueError(message)
                print(f"INVALID   {message}")
                issues.append(f"theme asset {src.name}")
                continue
            if check:
                if dst.is_file() and _sha256(src) == _sha256(dst):
                    print(f"current   {dst}")
                else:
                    print(f"OUTDATED  {dst}")
                    issues.append(f"theme asset {src.name}")
            else:
                themes_dst_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                print(f"synced    {dst}")
    else:
        _step("T3 Code theme assets (skipped: no profile theme or ~/.t3/userdata)")

    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2):
            print("\nOllama (optional for sys1): available")
    except OSError:
        print("\nOllama (optional for sys1): unavailable")

    print()
    if issues:
        print(f"Bootstrap check found issues: {', '.join(issues)}")
        return 1
    if check:
        print("==> All checks passed. Instance is fully synced.")
        return 0

    print("==> Bootstrap complete!")
    return 0
