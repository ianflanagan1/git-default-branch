"""Fixtures shared by the tests.

Every test starts with HOME pointed inside its temporary directory, so no real git config is
read, and git's init.defaultBranch unset.
"""

import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

_GIT_HOOK_VARIABLES = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_PREFIX",
    "GIT_EDITOR",
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_AUTHOR_DATE",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
    "GIT_COMMITTER_DATE",
)


def run_git(*args: str | Path) -> str:
    """git's output, stripped; fails the test when git fails."""
    return subprocess.run(
        ["git", *map(str, args)], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture(autouse=True)
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("NO_COLOR", "1")
    # A git hook runs with variables that point git at the repository being committed, and fix
    # the commit's author and date. Inside the hook they would reach the tests' own repositories.
    for name in _GIT_HOOK_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    _ = run_git("config", "--global", "user.name", "test")
    _ = run_git("config", "--global", "user.email", "test@example.com")
    _ = run_git("config", "--global", "commit.gpgsign", "false")
    return home


@pytest.fixture
def git() -> Callable[..., str]:
    """Runs git with the arguments given, strings or paths, and returns its output, stripped."""
    return run_git


@pytest.fixture
def make_repo(tmp_path: Path) -> Callable[[str, str], Path]:
    """Makes a repository called name, with one commit, on branch."""

    def make(name: str, branch: str) -> Path:
        repo = tmp_path / name
        _ = run_git("init", "--quiet", "--initial-branch", branch, repo)
        _ = run_git("-C", repo, "commit", "--quiet", "--allow-empty", "--message", "init")
        return repo

    return make


@pytest.fixture
def make_clone(tmp_path: Path) -> Callable[[Path, str], Path]:
    """Clones origin into a repository called name."""

    def make(origin: Path, name: str) -> Path:
        clone = tmp_path / name
        _ = run_git("clone", "--quiet", origin, clone)
        return clone

    return make
