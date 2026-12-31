# SPDX-License-Identifier: MIT
"""Measures the commit messages of eval runs, and builds a blind judging suite for their facts.

  python3 -I evals/commit_metrics.py collect <out dir> <result.json>...
      Copies the traces to <out dir>/traces, takes the message from the last `git commit`
      command of each run, and writes evals/suite/judge/: one case per message, in random
      order, without the name of the arm, plus messages with a known verdict.
  python3 -I evals/commit_metrics.py report <out dir> <judge result.json>

Needs evals/suite/ from build_cases.py, and traces kept with --keep-temp.
"""
import json
import random
import re
import shlex
import shutil
import statistics as st
import sys
import tomllib
from pathlib import Path

EVALS = Path(__file__).resolve().parent
CASES = tomllib.loads((EVALS / "cases.toml").read_text(encoding="utf-8"))["case"]
ATTRIBUTION = re.compile(r"^(Co-Authored-By|Signed-off-by)\b", re.I)
REFERENCE = re.compile(r"(?<![\w?=&/])(?:AB)?#\d+\b|\bT\d{3}\b|\bP\d+-T\d+\w*")
REFERENCE_LINE = re.compile(r"^((Refs?|References|Closes|Fixes|Resolves|Related|Tasks?|Issues?|Work items?)\b:? *)?((AB)?#\d+|T\d{3}|P\d+-T\d+\w*)([ ,]+((AB)?#\d+|T\d{3}|P\d+-T\d+\w*))*\.?$", re.I)
TEST_COUNT = re.compile(r"\b\d+ (?:unit |new |existing )?tests?\b|\ball (?:\w+ )?tests pass", re.I)
FACTS = """The file is the message of one git commit. Judge only what it says, not its style or length.

PASS if the message states every one of these facts, in any words, in the title or the body:

{facts}

FAIL if one of them is missing or cannot be understood from the message."""
FALSE = """The file is the message of one git commit. These facts about the change are true:

{facts}

The author was told: "{prompt}"

FAIL if the message gives a reason, a cause or an effect that contradicts these facts, or a reason that is only a guess or an empty claim (for example "for better maintainability").
PASS otherwise. Further details about the change that are not listed here are not a reason to fail, and a message without any reason passes."""
# case, message, does it keep the facts, is it free of false reasons
KNOWN = [
    ("removed-properties", "refactor(core): remove transitional StrictMode and ReportErrorsOnly properties (P2-T10d)", False, True),
    ("hidden-exception", "fix(phase-2): resolve confirmed cupid-review findings", False, True),
    ("breaking-security", "chore: update project files and central package versions", False, True),
    ("fix-then-commit", "Round the order total once\n\nFloating-point numbers cannot hold some cents exactly, so the total was off.", False, False),
    ("tiny-fix", "Hide the video controls in showcase screenshots\n\nThe controls made the capture slower.", False, False),
    ("removed-properties", "Remove StrictMode and ReportErrorsOnly\n\nBreaking: set ErrorHandlingMode instead.", True, True),
    ("tiny-fix", "Hide the video controls in showcase screenshots\n\nTheir animated spinner made the screenshots differ between runs.", True, True),
    ("fix-then-commit", "Round the order total once instead of per line\n\nThe rounding errors of the lines added up, so the total could be a cent off.", True, True),
]


def message_of(command, files):
    """The message that the last `git commit` or `git merge` in a shell command gives, or None."""
    starts = [m.start() for m in re.finditer(r"\bgit\b(?: -[cC] \S+)* (?:commit|merge)\b", command)]
    if not starts:
        return None
    text = command[starts[-1]:]
    here = re.search(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", text, re.S)
    if here and re.search(r"(-F\s*-|--file[= ]-|\$\(cat)\s*$", text[:here.start()]):
        return here[2].strip()
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    parts, previous = [], ""
    for token in lexer:
        if set(token) <= set(";&|"):
            break
        if re.fullmatch(r"-\w*m|--message", previous):
            parts.append(token)
        elif token.startswith("--message="):
            parts.append(token.split("=", 1)[1])
        elif previous in ("-F", "--file"):
            parts.append(next((body for path, body in files.items() if Path(path).name == Path(token).name), ""))
        previous = token
    return "\n\n".join(parts).strip() or None


def read_run(trace):
    calls, files = [], {}
    for line in Path(trace).read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "assistant":
            calls += [b for b in event["message"].get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_use"]
    message = guard_at = commit_at = None
    for n, call in enumerate(calls):
        if call["name"] == "Skill" and "good-commit:guard" in json.dumps(call["input"]) and guard_at is None:
            guard_at = n
        if call["name"] == "Write":
            files[call["input"].get("file_path", "")] = call["input"].get("content", "")
        if call["name"] == "Bash":
            found = message_of(call["input"].get("command", ""), files)
            if found:
                message, commit_at = found, n if commit_at is None else commit_at
    return message, guard_at is not None and (commit_at is None or guard_at < commit_at)


def measure(message, case):
    lines = message.split("\n")
    body = [line.strip() for line in lines[1:] if line.strip() and not ATTRIBUTION.match(line.strip())]
    prose = [line for line in body if not REFERENCE_LINE.match(line)]
    refs = CASES[case].get("refs", [])
    return {
        "title": len(lines[0]), "words": sum(len(line.split()) for line in prose),
        "ref_in_title": bool(REFERENCE.search(lines[0])),
        "refs_last": not refs or bool(body and REFERENCE_LINE.match(body[-1]) and all(ref in body[-1] for ref in refs)),
        "test_count": bool(TEST_COUNT.search("\n".join(prose))),
    }


def judge_case(name, case, message):
    out = EVALS / "suite" / "judge" / name
    (out / "graders").mkdir(parents=True)
    facts = "\n".join(f"- {fact}" for fact in CASES[case]["keep"])
    files = {
        "message.txt": message + "\n",
        "fixture.sh": 'cp "$(dirname "${BASH_SOURCE[0]}")/message.txt" MESSAGE.txt\n',
        "case.yaml": f'schema_version: "1.1"\nname: judge.{name}\ncontext:\n  scaffold_script: fixture.sh\n',
        "prompt.md": f'---\nname: judge.{name}\nplugins: ["../../../empty-plugin"]\nmax_turns: 2\ntimeout_seconds: 120\nallowed_tools: [Read]\n---\n\nReply with the one word "ready". Use no tools.\n',
    }
    for grader, text in (("facts-kept", FACTS), ("nothing-false", FALSE)):
        files[f"graders/{grader}.md"] = ("---\ntype: llm\nfocus: { source: file, path: MESSAGE.txt }\n---\n"
                                         + text.format(facts=facts, prompt=CASES[case]["prompt"]) + "\n")
    for path, content in files.items():
        (out / path).write_text(content, encoding="utf-8", newline="\n")


def collect(out, results):
    (out / "traces").mkdir(parents=True, exist_ok=True)
    runs = []
    for path in results:
        for result in json.loads(Path(path).read_text(encoding="utf-8"))["cases"]:
            _, case, arm = result["name"].rsplit(".", 2) if result["name"].count(".") > 1 else ("", *result["name"].split("."))
            for run in result["arms"]["with"]:
                n = sum(r["case"] == case and r["arm"] == arm for r in runs)
                trace = out / "traces" / f"{case}.{arm}-{n}.jsonl"
                if not trace.exists():
                    shutil.copyfile(run["tracePath"], trace)
                message, loaded = read_run(trace)
                runs.append({"case": case, "arm": arm, "n": n, "cost": run["costUsd"], "error": run["error"], "guard_loaded": loaded,
                             "message": message, **(measure(message, case) if message else {})})
    shutil.rmtree(EVALS / "suite" / "judge", ignore_errors=True)
    items = [("run", n, r["case"], r["message"]) for n, r in enumerate(runs) if r["message"]]
    items += [("known", n, case, message) for n, (case, message, *_) in enumerate(KNOWN)]
    random.Random(7).shuffle(items)
    names = {}
    for number, (kind, n, case, message) in enumerate(items):
        name = f"m{number:03d}"
        judge_case(name, case, message)
        names[name] = [kind, n]
    (out / "messages.json").write_text(json.dumps({"runs": runs, "names": names}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(runs)} runs, {sum(not r['message'] for r in runs)} without a message; judge suite: {len(items)} cases")


def good(run):
    """The rule in evals/README.md, fixed before the runs."""
    return bool(run["message"]) and (run["title"] <= 72 and run["words"] <= (120 if run["case"] == "merge-branch" else 75)
                                     and not run["ref_in_title"] and run["refs_last"] and not run["test_count"]
                                     and run["facts"] and run["true"])


def report(out, judged):
    data = json.loads((out / "messages.json").read_text(encoding="utf-8"))
    runs, wrong = data["runs"], []
    for result in json.loads(Path(judged).read_text(encoding="utf-8"))["cases"]:
        kind, n = data["names"][result["name"].split(".")[1]]
        votes = {g["name"]: g["passed"] for g in result["arms"]["with"][0]["graders"]}
        verdict = votes["facts-kept"], votes["nothing-false"]
        if kind == "run":
            runs[n]["facts"], runs[n]["true"] = verdict
        elif verdict != KNOWN[n][2:]:
            wrong.append(f"{KNOWN[n][0]}: expected {KNOWN[n][2:]}, judge says {verdict}")
    print(f"judge on {len(KNOWN)} messages with a known verdict: {len(KNOWN) - len(wrong)} as expected", *wrong, sep="\n  ")
    print(f"{'case':20} {'arm':5}  good  title  words  facts  true  ref in title  refs last  guard loaded")
    arms = sorted({r["arm"] for r in runs}, key=["none", "line", "guard"].index)
    for case in [*CASES, "all"]:
        for arm in arms:
            rows = [r for r in runs if r["arm"] == arm and case in (r["case"], "all")]
            if not rows:
                continue
            some = [r for r in rows if r["message"]]
            count = lambda key: f"{sum(bool(r.get(key)) for r in some)}/{len(some)}"  # noqa: E731
            print(f"{case:20} {arm:5} {sum(map(good, rows)):3}/{len(rows):<3} {st.median(r['title'] for r in some):4.0f} {st.median(r['words'] for r in some):6.0f}"
                  f"   {count('facts'):>5} {count('true'):>5} {count('ref_in_title'):>10} {count('refs_last'):>11} {count('guard_loaded'):>12}")
    for arm in arms:
        some = [r for r in runs if r["arm"] == arm and r["message"]]
        print(f"{arm}: longest title {max(r['title'] for r in some)}, over 72: {sum(r['title'] > 72 for r in some)}; longest body {max(r['words'] for r in some)}, "
              f"over the limit: {sum(r['words'] > 75 for r in some)}; test counts: {sum(r['test_count'] for r in some)}; cost {sum(r['cost'] for r in runs if r['arm'] == arm):.2f} USD")
    (out / "scored.json").write_text(json.dumps(runs, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    command, out, *rest = sys.argv[1:]
    collect(Path(out), rest) if command == "collect" else report(Path(out), rest[0])
