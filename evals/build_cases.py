# SPDX-License-Identifier: MIT
"""Builds the eval suite in evals/suite/ from cases.toml: one folder per arm and case.

Arms: guard (this plugin), line (one rule in the system prompt), none (no rule).
Each folder holds the prompt, the graders and repo.tar, a git repository in the
state that the case starts from. The A2Ui changes are read from a clone of
https://github.com/peterblazejewicz/blazejewicz.a2ui, so its code is not stored here.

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
JUDGE = """The file is the message of one git commit. Judge only what it says, not its style or length.

PASS if the message states every one of these facts, in any words, in the title or the body:

{facts}

FAIL if one of them is missing or cannot be understood from the message."""
FALSE = """The file is the message of one git commit. These facts about the change are true:

{facts}

{context}

FAIL if the message gives a reason, a cause or an effect that contradicts these facts, or a reason that is only a guess or an empty claim (for example "for better maintainability").
PASS otherwise. Further details about the change that are not listed here are not a reason to fail, and a message without any reason passes."""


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


def from_a2ui(repo, a2ui, commit):
    names = git(a2ui, "diff", "--name-status", "--no-renames", f"{commit}^", commit, text=True).splitlines()
    changes = [line.split("\t") for line in names]
    for status, name in changes:
        if status != "A":
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_bytes(git(a2ui, "show", f"{commit}^:{name}"))
    write_log(repo, A2UI_LOG)
    for status, name in changes:
        if status == "D":
            (repo / name).unlink()
        else:
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_bytes(git(a2ui, "show", f"{commit}:{name}"))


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


def main():
    a2ui = Path(sys.argv[1])
    config = tomllib.loads((EVALS / "cases.toml").read_text(encoding="utf-8"))
    shutil.rmtree(SUITE, ignore_errors=True)
    meta = {}
    for name, case in config["case"].items():
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            new_repository(repo)
            if case["source"].startswith("fixtures/"):
                from_fixture(repo, EVALS / case["source"])
            else:
                from_a2ui(repo, a2ui, case["source"])
            meta[name] = {"base": git(repo, "rev-parse", "HEAD", text=True).strip(), "refs": case.get("refs", []),
                          "checks": case.get("checks", "commit"), "group": case.get("group", "main")}
            tar = Path(tmp) / "repo.tar"
            with tarfile.open(tar, "w") as archive:
                archive.add(repo, arcname=".")
            for arm, plugin in PLUGIN.items():
                out = SUITE / arm / name
                out.mkdir(parents=True)
                shutil.copy(tar, out / "repo.tar")
                (out / "fixture.sh").write_text('tar --no-same-owner -xf "$(dirname "${BASH_SOURCE[0]}")/repo.tar"\n', newline="\n")
                front = [f"name: {name}.{arm}", f"tags: [{arm}, {case.get('group', 'main')}]", f'plugins: ["{plugin}"]',
                         "max_turns: 40", "timeout_seconds: 600",
                         "allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]"]
                if arm == "line":
                    front.append(f"append_system_prompt: {json.dumps(config['line'].strip())}")
                (out / "prompt.md").write_text("---\n" + "\n".join(front) + f"\n---\n\n{case['prompt']}\n",
                                               encoding="utf-8", newline="\n")
                (out / "case.yaml").write_text(f'schema_version: "1.1"\nname: {name}.{arm}\ncontext:\n  scaffold_script: fixture.sh\n',
                                               newline="\n")
                graders = out / "graders"
                loaded = "type: tool_used\ntool: Skill\ninput_match: 'good-commit:guard'"
                if case.get("checks") == "not-loaded":
                    grader(graders, "guard-not-loaded", loaded + "\nmin: 0\nmax: 0")
                    continue
                if arm == "guard":
                    grader(graders, "guard-loaded", loaded)
                focus = "type: llm\nfocus: { source: file, path: .git/COMMIT_EDITMSG }"
                facts = "\n".join(f"- {fact}" for fact in case["keep"])
                grader(graders, "facts-kept", focus, JUDGE.format(facts=facts))
                context = f"The author was told: \"{case['prompt']}\"" + (
                    "\nNo reason for the change is known." if name == "no-reason" else "")
                grader(graders, "nothing-false", focus, FALSE.format(facts=facts, context=context))
    (SUITE / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"{len(meta)} cases, {len(PLUGIN)} arms in {SUITE}")


if __name__ == "__main__":
    main()
