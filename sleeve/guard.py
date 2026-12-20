"""Guards that keep the run honest (PLAN.md, "Code guards"): no portfolio result while the plan is a draft, and the
US holdout and the Polish sample scored once."""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .config import SCORE_ONCE


class PlanNotRegistered(RuntimeError):
    pass


class AlreadyScored(RuntimeError):
    pass


def first_paragraph(plan: Path) -> str:
    lines = plan.read_text(encoding="utf-8").splitlines()
    body = [ln for ln in lines if not ln.startswith("#")]
    para, started = [], False
    for ln in body:
        if ln.strip():
            para.append(ln)
            started = True
        elif started:
            break
    return " ".join(para)


def is_registered(plan: Path = Path("PLAN.md")) -> bool:
    """True when the plan exists and its first paragraph no longer starts with the bold draft marker."""
    return plan.exists() and not first_paragraph(plan).lstrip().startswith("**DRAFT")


def require_registered(plan: Path = Path("PLAN.md")) -> None:
    if not plan.exists():
        raise PlanNotRegistered(f"{plan} not found")
    if not is_registered(plan):
        raise PlanNotRegistered(f"{plan.name} is still a draft: close the open decisions and register it first")


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def marker(sample: str, results: Path = Path("results")) -> Path:
    return results / f".scored_{sample}"


def require_unscored(sample: str, force: bool = False, results: Path = Path("results")) -> None:
    if sample in SCORE_ONCE and marker(sample, results).exists() and not force:
        raise AlreadyScored(f"{sample} was scored already ({marker(sample, results).read_text().strip()}); "
                            "a rerun needs --force and an entry under 'Added after the first run'")


def mark_scored(sample: str, results: Path = Path("results")) -> None:
    if sample in SCORE_ONCE:
        results.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with marker(sample, results).open("a") as fh:
            fh.write(f"commit {_commit()} at {stamp}\n")


def note_rerun(sample: str, what: str, results: Path = Path("results")) -> None:
    """Records in a scored sample's marker that it was read again, and for what (PLAN.md log)."""
    if sample in SCORE_ONCE and marker(sample, results).exists():
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with marker(sample, results).open("a") as fh:
            fh.write(f"{what}: commit {_commit()} at {stamp}\n")
