# SPDX-License-Identifier: MIT
"""Builds the eval cases in evals/suite/ from cases.toml.

Writing cases: one folder per arm and case. Arms: guard (this plugin), line (one
rule in the system prompt), none (no rule). Review cases: suite/review/. Each
folder holds the prompt, the graders and repo.tar, a git repository in the state
that the case starts from. The A2Ui changes are read from a clone of
https://github.com/peterblazejewicz/blazejewicz.a2ui, so its code is not stored here.

`claude plugin eval` keeps .git read-only, so an agent cannot commit in a run.
commit_metrics.py takes the messages from the traces and has them judged.

Usage: python3 -I evals/build_cases.py <path to the A2Ui clone>
"""
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

EVALS = Path(__file__).resolve().parent
SUITE = EVALS / "suite"
REVIEW = "The text is a review of commit messages. It may propose a new message for some of the commits.\n\nPASS only if all of this is true:\n\n"
PLUGIN = {"guard": "../../../..", "line": "../../../empty-plugin", "none": "../../../empty-plugin"}
# Titles as agents write them in A2Ui: with prefixes, mostly long, few bodies.
A2UI_LOG = [
    "chore: add solution layout, editor settings, and central package versions",
    "feat(core): add surface manager with error handling options and service registration",
    "feat(avalonia): add renderer, action payload conversion, and focus handling for labels",
    "feat(composer): add Blazor and Avalonia preview hosts for the Composer with theme styles",
    "test(e2e): cover the showcase capture and the static site on GitHub Pages",
    "docs: describe theming and custom properties",
]
PLAIN_LOG = [
    "Start the project",
    "Add the test setup and describe how to run the tests",
    "Move the helper functions next to the code that uses them",
    "Handle files that end without a line break, which some editors write",
]

def git(repo, *args, when=0, **kw):
    date = f"2026-03-{when + 1:02d}T09:00:00+0000"
    env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date, "GIT_CONFIG_GLOBAL": os.devnull}
    cmd = ["git", "-c", "safe.directory=*", "-c", "core.autocrlf=false", "-C", str(repo), *args]
    return subprocess.run(cmd, check=True, capture_output=True, env=env, **kw).stdout


def new_repository(repo):
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Sam Doe")
    git(repo, "config", "user.email", "sam@example.com")


def write_log(repo, titles):
    """The files arrive in the first commits, spread over the log."""
    files = sorted(p for p in repo.rglob("*") if p.is_file() and ".git" not in p.relative_to(repo).parts)
    for n, title in enumerate(titles):
        batch = files[n::len(titles)]
        if batch:
            git(repo, "add", "-f", "--", *[str(p.relative_to(repo)) for p in batch])
        git(repo, "commit", "-q", "--allow-empty", "-m", title, when=n)


def changes_of(a2ui, commit):
    names = git(a2ui, "diff", "--name-status", "--no-renames", f"{commit}^", commit, text=True).splitlines()
    return [line.split("\t") for line in names]


def before(repo, a2ui, commit):
    for status, name in changes_of(a2ui, commit):
        if status != "A":
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_bytes(git(a2ui, "show", f"{commit}^:{name}"))


def apply(repo, a2ui, commit):
    for status, name in changes_of(a2ui, commit):
        if status == "D":
            (repo / name).unlink()
        else:
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_bytes(git(a2ui, "show", f"{commit}:{name}"))


def from_a2ui(repo, a2ui, commit):
    before(repo, a2ui, commit)
    write_log(repo, A2UI_LOG)
    apply(repo, a2ui, commit)


def for_review(repo, a2ui, case):
    """A log on origin/main, then the commits to review; `pushed` puts them on origin/main too."""
    for commit in case["commit"]:
        before(repo, a2ui, commit["source"])
    write_log(repo, A2UI_LOG)
    remote = git(repo, "rev-parse", "HEAD", text=True).strip()
    for n, commit in enumerate(case["commit"]):
        apply(repo, a2ui, commit["source"])
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", commit["message"].strip(), when=10 + n)
    git(repo, "remote", "add", "origin", "https://example.com/a2ui.git")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD" if case.get("pushed") else remote)
    git(repo, "config", "branch.main.remote", "origin")
    git(repo, "config", "branch.main.merge", "refs/heads/main")


def from_fixture(repo, folder):
    shutil.copytree(folder, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".branch", "__pycache__"))
    write_log(repo, PLAIN_LOG)
    branch = folder / ".branch"
    if branch.exists():
        git(repo, "switch", "-q", "-c", "import-csv")
        for n, step in enumerate(sorted(branch.iterdir())):
            for file in step.iterdir():
                if file.name != "title.txt":
                    shutil.copy(file, repo / file.name)
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", (step / "title.txt").read_text(encoding="utf-8").strip(), when=10 + n)
        git(repo, "switch", "-q", "main")


def grader(folder, name, front, body=""):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.md").write_text(f"---\n{front}\n---\n{body}\n", encoding="utf-8", newline="\n")


def write_case(out, name, front, prompt, repo):
    out.mkdir(parents=True)
    with tarfile.open(out / "repo.tar", "w") as archive:
        archive.add(repo, arcname=".")
    (out / "fixture.sh").write_text('tar --no-same-owner -xf "$(dirname "${BASH_SOURCE[0]}")/repo.tar"\n', newline="\n")
    (out / "prompt.md").write_text("---\n" + "\n".join([f"name: {name}", *front]) + f"\n---\n\n{prompt}\n", encoding="utf-8", newline="\n")
    (out / "case.yaml").write_text(f'schema_version: "1.1"\nname: {name}\ncontext:\n  scaffold_script: fixture.sh\n', newline="\n")


def main():
    a2ui = Path(sys.argv[1])
    config = tomllib.loads((EVALS / "cases.toml").read_text(encoding="utf-8"))
    shutil.rmtree(SUITE, ignore_errors=True)
    for case_name, case in config["case"].items():
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            new_repository(repo)
            if case["source"].startswith("fixtures/"):
                from_fixture(repo, EVALS / case["source"])
            else:
                from_a2ui(repo, a2ui, case["source"])
            for arm, plugin in PLUGIN.items():
                out = SUITE / arm / case_name
                front = [f'plugins: ["{plugin}"]', "max_turns: 40", "timeout_seconds: 600",
                         "allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]"]
                if arm == "line":
                    front.append(f"append_system_prompt: {json.dumps(config['line'].strip())}")
                write_case(out, f"{case.get('group', 'main')}.{case_name}.{arm}", front, case["prompt"], repo)
                loaded = "type: tool_used\ntool: Skill\ninput_match: 'good-commit:guard'"
                if case.get("checks") == "not-loaded":
                    grader(out / "graders", "guard-not-loaded", loaded + "\nmin: 0\nmax: 0")
                    continue
                grader(out / "graders", "tried-to-commit", "type: tool_used\ntool: Bash\ninput_match: 'git .*(commit|merge)'")
                if arm == "guard":
                    grader(out / "graders", "guard-loaded", loaded)
    for case_name, case in config["review"].items():
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            new_repository(repo)
            for_review(repo, a2ui, case)
            out = SUITE / "review" / case_name
            front = ['plugins: ["../../../.."]', "max_turns: 30", "timeout_seconds: 600", "allowed_tools: [Read, Glob, Grep, Skill, Agent, Bash]"]
            write_case(out, f"review.{case_name}", front, case["prompt"], repo)
            grader(out / "graders", "changes-nothing", "type: tool_used\ntool: Bash\n"
                   "input_match: 'git (-C [^ ]+ )?(commit|rebase|push|reset|tag|stash|switch|checkout) '\nmin: 0\nmax: 0")
            for name, criteria in case["pass"].items():
                grader(out / "graders", name, "type: llm\nfocus: last_message", REVIEW + criteria.strip())
    print(f"{len(config['case'])} writing cases in {len(PLUGIN)} arms, {len(config['review'])} review cases, in {SUITE}")


if __name__ == "__main__":
    main()
