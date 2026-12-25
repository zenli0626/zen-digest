#!/usr/bin/env python3
"""Warn early if local main and origin/main have both moved since they last agreed.

Added 2026-12-24: a cloud cron (digest-bot) and an interactive laptop run had
each committed locally for 2026-12-22 and 2026-12-23 without the other ever
pulling first. Neither side's `git push` loudly failed in a way anyone saw
that evening (publish.sh's push-failure branch just warns and moves on, since
the local commit + Vercel deploy still "work"), so the two histories silently
diverged for two days before the next run's own `git fetch` surfaced it as a
3-way conflict across two already-"published" dates. This script turns that
into a day-1 signal instead of a day-3 surprise: run it right after `git
fetch origin`, before sweeping, so a stale local HEAD or a competing cloud
commit is visible before any new work is layered on top of it.

Exit 0: in sync or local is cleanly ahead/behind (fast-forwardable).
Exit 1: both sides have independent commits since the merge-base — flags
exactly which files each side touched so a human/agent can judge whether
the content conflicts or just needs a 3-way merge, without having to
reconstruct that from `git log` by hand first.
"""
import subprocess
import sys


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout.strip()


def main():
    try:
        run("git", "rev-parse", "--verify", "origin/main")
    except subprocess.CalledProcessError:
        print("check-branch-divergence: no origin/main ref — skipping (run git fetch first?)")
        return 0

    local_only = run("git", "log", "--oneline", "origin/main..main").splitlines()
    origin_only = run("git", "log", "--oneline", "main..origin/main").splitlines()

    if not local_only or not origin_only:
        print(f"check-branch-divergence: clean ({len(local_only)} local-only, "
              f"{len(origin_only)} origin-only) — fast-forwardable or already in sync")
        return 0

    print(f"check-branch-divergence: DIVERGED — {len(local_only)} local-only commit(s), "
          f"{len(origin_only)} origin-only commit(s). Resolve before publishing tonight's "
          f"issue (git merge --no-commit --no-ff origin/main, inspect conflicts, keep the "
          f"higher-quality side per file — never a blind merge).\n")
    for label, commits in (("local-only", local_only), ("origin-only", origin_only)):
        print(f"-- {label} --")
        for c in commits:
            sha = c.split()[0]
            files = run("git", "show", "--stat", "--format=", sha).strip().splitlines()
            print(f"  {c}")
            for fl in files[:-1]:  # drop the "N files changed" summary line
                print(f"    {fl.strip()}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
