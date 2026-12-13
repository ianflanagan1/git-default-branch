"""The git-default-branch command that uv installs into .venv/bin."""

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

BIN = Path(sys.prefix) / "bin" / "git-default-branch"


def launch(*args: str | Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [BIN, *map(str, args)],
        capture_output=True,
        text=True,
        cwd=cwd,
        env=os.environ.copy(),
        check=False,
    )


def test_it_prints_the_default_branch_alone_for_scripts_to_read(
    make_repo: Callable[[str, str], Path], make_clone: Callable[[Path, str], Path]
):
    clone = make_clone(make_repo("origin", "trunk"), "clone")
    result = launch(cwd=clone)
    assert (result.returncode, result.stdout, result.stderr) == (0, "trunk\n", "")


def test_it_reads_the_repository_given_rather_than_the_current_one(
    make_repo: Callable[[str, str], Path],
    make_clone: Callable[[Path, str], Path],
    tmp_path: Path,
):
    clone = make_clone(make_repo("origin", "trunk"), "clone")
    result = launch(clone, cwd=tmp_path)
    assert (result.returncode, result.stdout) == (0, "trunk\n")


def test_when_it_cannot_tell_it_prints_nothing_and_says_why_on_stderr(
    git: Callable[..., str], make_repo: Callable[[str, str], Path]
):
    repo = make_repo("repo", "main")
    _ = git("-C", repo, "branch", "master")
    result = launch(cwd=repo)
    assert (result.returncode, result.stdout) == (1, "")
    assert result.stderr == (
        "⚠️ Can't tell the default branch: there's no remote, and both main and master exist. "
        "Set it with: git config default-branch.name <branch>\n"
    )


def test_offline_it_does_not_ask_the_remote(
    git: Callable[..., str],
    make_repo: Callable[[str, str], Path],
    make_clone: Callable[[Path, str], Path],
):
    origin = make_repo("origin", "trunk")
    clone = make_clone(origin, "clone")
    _ = git("-C", clone, "remote", "set-head", "origin", "--delete")
    _ = git("-C", clone, "branch", "--move", "trunk", "main")
    assert launch("--offline", cwd=clone).stdout == "main\n"
    assert launch(cwd=clone).stdout == "trunk\n"


def test_outside_a_repository_it_says_so(tmp_path: Path):
    result = launch(cwd=tmp_path)
    assert (result.returncode, result.stdout) == (1, "")
    assert result.stderr == f"⚠️ Not a git repository: {tmp_path.resolve()}\n"


def test_git_runs_it_as_a_subcommand(
    make_repo: Callable[[str, str], Path], make_clone: Callable[[Path, str], Path]
):
    clone = make_clone(make_repo("origin", "trunk"), "clone")
    env = os.environ | {"PATH": f"{BIN.parent}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(
        ["git", "default-branch"], capture_output=True, text=True, cwd=clone, env=env, check=False
    )
    assert result.stdout == "trunk\n"
