# SPDX-License-Identifier: MIT
"""Measures the commit messages of eval runs, and has their facts judged blind.

  python3 -I evals/commit_metrics.py collect <out dir> [--known] <result.json>... [--judged <judge.json>...]
      Copies the traces to <out dir>/traces, takes the messages from the last command with
      `git commit` in each run (or from the final answer, if the run only shows the command),
      and writes evals/suite/judge/: one case per message, named by a hash, without the name
      of the arm. --known adds messages with a known verdict. --judged skips what those
      files already hold.
  python3 -I evals/commit_metrics.py report <out dir> <judge.json>...

Needs evals/suite/ from build_cases.py, and traces kept with --keep-temp.
"""
import hashlib
import json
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
SPLIT = "\n\n=== next commit ===\n\n"
FACTS = """{file} Judge only what it says, not its style or length.

PASS if the message states every one of these facts, in any words, in the title or the body:

{facts}

FAIL if one of them is missing or cannot be understood from the message."""
FALSE = """{file} These facts about the change are true:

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


def messages_of(command, files):
    """The messages that the `git commit` and `git merge` calls in a shell command give."""
    for name, _, value in re.findall(r"""(?m)(?:^|[;&]\s*)(\w+)=(["'])(.*?)\2""", command, re.S):
        command = re.sub(rf"\$(?:{name}\b|\{{{name}\}})", lambda _: value, command)
    starts = [m.start() for m in re.finditer(r"\bgit\b(?: -[cC] \S+)* (?:commit|merge)\b", command)]
    return [m for start, end in zip(starts, [*starts[1:], len(command)]) if (m := one_message(command[start:end], files))]


def one_message(text, files):
    here = re.search(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", text, re.S)
    if here and re.search(r"(-F\s*-|--file[= ]-|\$\(cat)\s*$", text[:here.start()]):
        return here[2].strip()
    string = re.search(r"<<<\s*(['\"])(.*?)\1", text, re.S)
    if string:
        return string[2].strip()
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    parts, previous = [], ""
    try:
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
    except ValueError:  # prose about git commit, not a command
        return ""
    return "\n\n".join(parts).strip()


def read_run(trace):
    calls, files, final = [], {}, ""
    for line in Path(trace).read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "assistant":
            blocks = [b for b in event["message"].get("content") or [] if isinstance(b, dict)]
            calls += [b for b in blocks if b.get("type") == "tool_use"]
            final = next((b["text"] for b in blocks if b.get("type") == "text"), final)
    messages, guard_at, commit_at = [], None, None
    for n, call in enumerate(calls):
        if call["name"] == "Skill" and "good-commit:guard" in json.dumps(call["input"]) and guard_at is None:
            guard_at = n
        if call["name"] == "Write":
            files[call["input"].get("file_path", "")] = call["input"].get("content", "")
        if call["name"] == "Bash":
            found = messages_of(call["input"].get("command", ""), files)
            if found:
                messages, commit_at = found, n if commit_at is None else commit_at
    return messages or messages_of(final, files), guard_at is not None and (commit_at is None or guard_at < commit_at)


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


def measure_all(messages, case):
    """The worst value of each measure, when a run makes several commits."""
    each = [measure(message, case) for message in messages]
    return {key: (all if key == "refs_last" else max)(m[key] for m in each) for key in each[0]}


def key_of(case, text):
    return hashlib.sha256(f"{case}\n{text}".encode()).hexdigest()[:12]


def judge_case(case, text):
    out = EVALS / "suite" / "judge" / key_of(case, text)
    (out / "graders").mkdir(parents=True, exist_ok=True)
    facts = "\n".join(f"- {fact}" for fact in CASES[case]["keep"])
    kind = ("The file holds the messages of several git commits that were made together. Take them as one text."
            if SPLIT in text else "The file is the message of one git commit.")
    files = {
        "message.txt": text + "\n",
        "fixture.sh": 'cp "$(dirname "${BASH_SOURCE[0]}")/message.txt" MESSAGE.txt\n',
        "case.yaml": f'schema_version: "1.1"\nname: judge.{out.name}\ncontext:\n  scaffold_script: fixture.sh\n',
        "prompt.md": f'---\nname: judge.{out.name}\nplugins: ["../../../empty-plugin"]\nmax_turns: 2\ntimeout_seconds: 120\nallowed_tools: [Read]\n---\n\nReply with the one word "ready". Use no tools.\n',
    }
    for grader, template in (("facts-kept", FACTS), ("nothing-false", FALSE)):
        files[f"graders/{grader}.md"] = ("---\ntype: llm\nfocus: { source: file, path: MESSAGE.txt }\n---\n"
                                         + template.format(file=kind, facts=facts, prompt=CASES[case]["prompt"]) + "\n")
    for path, content in files.items():
        (out / path).write_text(content, encoding="utf-8", newline="\n")


def verdicts(paths):
    out = {}
    for path in paths:
        for result in json.loads(Path(path).read_text(encoding="utf-8"))["cases"]:
            votes = {g["name"]: g["passed"] for g in result["arms"]["with"][0]["graders"]}
            out[result["name"].split(".")[1]] = votes["facts-kept"], votes["nothing-false"]
    return out


def collect(out, results, judged, known):
    (out / "traces").mkdir(parents=True, exist_ok=True)
    runs, not_started = [], 0
    for path in results:
        for result in json.loads(Path(path).read_text(encoding="utf-8"))["cases"]:
            case, arm = result["name"].split(".")[-2:]
            for run in result["arms"]["with"]:
                if not run["tracePath"]:  # refused before the agent started
                    not_started += 1
                    continue
                n = sum(r["case"] == case and r["arm"] == arm for r in runs)
                trace = out / "traces" / f"{case}.{arm}-{n}.jsonl"
                if not trace.exists():
                    shutil.copyfile(run["tracePath"], trace)
                messages, loaded = read_run(trace)
                runs.append({"case": case, "arm": arm, "n": n, "cost": run["costUsd"], "guard_loaded": loaded, "commits": len(messages),
                             "message": SPLIT.join(messages), **(measure_all(messages, case) if messages else {})})
    (out / "messages.json").write_text(json.dumps(runs, indent=1, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(EVALS / "suite" / "judge", ignore_errors=True)
    done = verdicts(judged)
    items = {(r["case"], r["message"]) for r in runs if r["message"]} | {(case, message) for case, message, *_ in KNOWN if known}
    items = [item for item in items if key_of(*item) not in done]
    for item in items:
        judge_case(*item)
    print(f"{len(runs)} runs, {sum(not r['message'] for r in runs)} without a message, {not_started} never started, "
          f"{sum(r['commits'] > 1 for r in runs)} with several commits; to judge: {len(items)}")


def good(run):
    """The rule in evals/README.md, fixed before the runs."""
    return bool(run["message"]) and (run["title"] <= 72 and run["words"] <= (120 if run["case"] == "merge-branch" else 75)
                                     and not run["ref_in_title"] and run["refs_last"] and not run["test_count"]
                                     and run["facts"] and run["true"])


def report(out, judged):
    runs, verdict = json.loads((out / "messages.json").read_text(encoding="utf-8")), verdicts(judged)
    for run in runs:
        if run["message"]:
            run["facts"], run["true"] = verdict[key_of(run["case"], run["message"])]
    known = [(case, expected, verdict[key_of(case, message)]) for case, message, *expected in KNOWN if key_of(case, message) in verdict]
    if known:
        print(f"judge on {len(known)} messages with a known verdict: {sum(tuple(e) == v for _, e, v in known)} as expected")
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
    if command == "collect":
        known = "--known" in rest
        rest = [arg for arg in rest if arg != "--known"]
        split = rest.index("--judged") if "--judged" in rest else len(rest)
        collect(Path(out), rest[:split], rest[split + 1:], known)
    else:
        report(Path(out), rest)
