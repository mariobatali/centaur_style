"""Unified CLI entrypoint for Centaur T3 (`uv run centaur ...`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from centaur_t3 import __version__, bootstrap, paths, rules, skills, sys1, wiki


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="centaur",
        description="Centaur T3 cross-platform control plane (Windows T3 Code + Linux/OMP)",
    )
    ap.add_argument("--version", action="version", version=f"centaur-t3 {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    # bootstrap
    p_boot = sub.add_parser("bootstrap", help="Install or audit the complete Centaur T3 setup")
    p_boot.add_argument("--check", action="store_true", help="Read-only audit (exit 1 on drift)")
    p_boot.add_argument("--profile", help="Machine profile override (e.g. example-windows, linux-server, core)")

    # check (alias for bootstrap --check)
    p_chk = sub.add_parser("check", help="Alias for `centaur bootstrap --check`")
    p_chk.add_argument("--profile", help="Machine profile override")

    # sync-rules
    p_rules = sub.add_parser("sync-rules", help="Compose and install global rules into provider files")
    p_rules.add_argument("--check", action="store_true", help="Check for drift without writing")
    p_rules.add_argument("--profile", help="Machine profile override")

    # sync-skills
    p_skills = sub.add_parser("sync-skills", help="Install, update, or verify global skills")
    mode = p_skills.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Check for drift without writing")
    mode.add_argument("--update", action="store_true", help="Fast-forward pull upstream git skills")

    memory = sub.add_parser("wiki", help="Read or validate a private Markdown wiki")
    actions = memory.add_subparsers(dest="action", required=True)
    lint = actions.add_parser("lint", help="Check page structure, dates, index and links")
    brief = actions.add_parser("brief", help="List relevant pages or find cited notes")
    for action in (lint, brief):
        source = action.add_mutually_exclusive_group()
        source.add_argument("--root", type=Path, help="Wiki folder instead of profile wiki.path")
        source.add_argument("--profile", help="Machine profile override")
    brief.add_argument("--project", help="Include this project's notes alongside shared notes")
    brief.add_argument("--limit", type=int, choices=range(1, 11), default=5)
    brief.add_argument("query", nargs="?", default="", help="Quoted keywords")

    # sys1 (pass-through to sys1.main)
    sub.add_parser("sys1", help="Run local multimodal System-1 decision engine", add_help=False)

    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    try:
        return _dispatch(argv)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"centaur: {exc}", file=sys.stderr)
        return 1


def _dispatch(argv: list[str] | None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv and raw_argv[0] == "sys1":
        try:
            sys1.main(raw_argv[1:])
            return 0
        except SystemExit as exc:
            return int(exc.code) if isinstance(exc.code, int) else 1

    ap = build_parser()
    args = ap.parse_args(raw_argv)

    if args.command == "wiki":
        root = args.root or wiki.configured_root(paths.get_profile_dir(paths.detect_profile(args.profile)))
        if root is None:
            ap.error("configure wiki.path in your profile or pass --root DIR")
        if args.action == "lint":
            return wiki.lint(root)
        print(wiki.brief(root, args.project, args.query, args.limit))
        return 0

    if args.command in {"bootstrap", "check"}:
        return bootstrap.run_bootstrap(
            check=args.command == "check" or args.check,
            profile=args.profile,
        )
    if args.command == "sync-rules":
        return rules.sync_rules(check=args.check, profile=args.profile)
    if args.command == "sync-skills":
        return skills.sync_skills(check=args.check, update=args.update)

    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
